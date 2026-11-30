"""Low-overhead Windows system sampler (stdlib only).

Uses documented Win32 calls through ``ctypes`` for CPU total / process CPU /
RAM, and optional ``nvidia-smi`` for GPU utilization and dedicated memory.
It does not inject, hook or read game memory.

Known limits (documented, not silently ignored):
- Per-core CPU is not sampled; ``GetSystemTimes`` is aggregate. A per-core
  implementation needs NtQuerySystemInformation and is deferred.
- GPU counters are NVIDIA-only via nvidia-smi. AMD/Intel report ``None``.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass(slots=True)
class SystemSample:
    t: float
    proc_cpu_pct: Optional[float] = None      # % of one core * cores = process
    proc_cpu_total_pct: Optional[float] = None
    proc_working_set_mb: Optional[float] = None
    sys_cpu_pct: Optional[float] = None
    ram_used_mb: Optional[float] = None
    ram_used_pct: Optional[float] = None
    gpu_util_pct: Optional[float] = None
    gpu_mem_used_mb: Optional[float] = None


if hasattr(ctypes, "windll"):
    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _psapi = ctypes.WinDLL("psapi", use_last_error=True)

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wt.DWORD), ("dwHighDateTime", wt.DWORD)]

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", wt.DWORD),
            ("dwMemoryLoad", wt.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wt.DWORD),
            ("PageFaultCount", wt.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    def _ft_to_int(ft: FILETIME) -> int:
        return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

    _PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    _PROCESS_VM_READ = 0x0010

    class _Win:
        def __init__(self) -> None:
            self.clock = time.perf_counter()

        def cpu_times(self) -> tuple[int, int, int]:
            idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
            _k32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
            return _ft_to_int(idle), _ft_to_int(kernel), _ft_to_int(user)

        def process_times(self, handle) -> tuple[int, int, int, int]:
            creation, exit_, kernel, user = FILETIME(), FILETIME(), FILETIME(), FILETIME()
            _k32.GetProcessTimes(handle, ctypes.byref(creation), ctypes.byref(exit_),
                                 ctypes.byref(kernel), ctypes.byref(user))
            return (_ft_to_int(creation), _ft_to_int(exit_),
                    _ft_to_int(kernel), _ft_to_int(user))

        def open_process(self, pid: int):
            return _k32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION | _PROCESS_VM_READ,
                                    False, pid)

        def close(self, handle) -> None:
            if handle:
                _k32.CloseHandle(handle)

        def memory(self) -> tuple[float, float]:
            mem = MEMORYSTATUSEX()
            mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            _k32.GlobalMemoryStatusEx(ctypes.byref(mem))
            used_mb = (mem.ullTotalPhys - mem.ullAvailPhys) / (1024 * 1024)
            return used_mb, float(mem.dwMemoryLoad)

        def process_memory_mb(self, handle) -> Optional[float]:
            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            if _psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return counters.WorkingSetSize / (1024 * 1024)
            return None

    _WIN = _Win()
else:  # pragma: no cover - non-Windows
    _WIN = None


class GpuProbe:
    def __init__(self) -> None:
        self.exe = shutil.which("nvidia-smi")
        self.available = self.exe is not None

    def sample(self) -> tuple[Optional[float], Optional[float]]:
        if not self.available:
            return None, None
        try:
            out = subprocess.run(
                [self.exe, "--query-gpu=utilization.gpu,memory.used",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=2.0,
                creationflags=0x08000000,  # CREATE_NO_WINDOW
            )
            line = out.stdout.strip().splitlines()[0]
            util, mem = [x.strip() for x in line.split(",")[:2]]
            return float(util), float(mem)
        except Exception:
            return None, None


class SystemSampler:
    """Sample in a background thread for the lifetime of the context."""

    def __init__(self, pid: Optional[int] = None, interval: float = 1.0,
                 gpu: bool = True) -> None:
        self.pid = pid
        self.interval = max(0.1, interval)
        self.samples: list[SystemSample] = []
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._gpu = GpuProbe() if gpu else None
        self._cpu_cores = 0
        self._handle = None
        self.unavailable: list[str] = []

    def _sample_once(self) -> SystemSample:
        s = SystemSample(t=time.time())
        if _WIN is not None:
            idle, kernel, user = _WIN.cpu_times()
            total = idle + kernel + user
            if hasattr(self, "_last_sys") and total > self._last_sys[0]:
                d_total = total - self._last_sys[0]
                d_idle = idle - self._last_sys[1]
                s.sys_cpu_pct = round(100.0 * (d_total - d_idle) / d_total, 2)
            self._last_sys = (total, idle)

            used_mb, used_pct = _WIN.memory()
            s.ram_used_mb = round(used_mb, 1)
            s.ram_used_pct = used_pct

            if self._handle is None and self.pid:
                self._handle = _WIN.open_process(self.pid)
            if self._handle:
                _, _, k, u = _WIN.process_times(self._handle)
                ptotal = k + u
                now = time.perf_counter()
                if hasattr(self, "_last_proc") and now > self._last_proc[0]:
                    dt = now - self._last_proc[0]
                    # FILETIME ticks are 100 ns.
                    s.proc_cpu_total_pct = round(
                        100.0 * (ptotal - self._last_proc[1]) / (dt * 10_000_000), 2)
                self._last_proc = (now, ptotal)
                ws = _WIN.process_memory_mb(self._handle)
                if ws is not None:
                    s.proc_working_set_mb = round(ws, 1)
        else:
            self.unavailable.append("win32 CPU/RAM sampler requires Windows")

        if self._gpu is not None:
            util, mem = self._gpu.sample()
            s.gpu_util_pct = util
            s.gpu_mem_used_mb = mem
            if util is None:
                self.unavailable.append("GPU probe unavailable (nvidia-smi not found)")
        return s

    def _run(self) -> None:
        while not self._stop.wait(self.interval):
            self.samples.append(self._sample_once())

    def __enter__(self) -> "SystemSampler":
        self._sample_once()  # prime deltas
        self._thread = threading.Thread(target=self._run, name="flux-sysmon", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3.0)
        if _WIN is not None and self._handle:
            _WIN.close(self._handle)
            self._handle = None

    def summary(self) -> dict:
        def avg(key: str) -> Optional[float]:
            vals = [getattr(x, key) for x in self.samples if getattr(x, key) is not None]
            return round(sum(vals) / len(vals), 2) if vals else None

        def peak(key: str) -> Optional[float]:
            vals = [getattr(x, key) for x in self.samples if getattr(x, key) is not None]
            return round(max(vals), 2) if vals else None

        return {
            "samples": len(self.samples),
            "cpu_total_avg_pct": avg("sys_cpu_pct"),
            "cpu_total_peak_pct": peak("sys_cpu_pct"),
            "proc_cpu_avg_total_pct": avg("proc_cpu_total_pct"),
            "proc_cpu_peak_total_pct": peak("proc_cpu_total_pct"),
            "proc_working_set_avg_mb": avg("proc_working_set_mb"),
            "proc_working_set_peak_mb": peak("proc_working_set_mb"),
            "ram_used_avg_mb": avg("ram_used_mb"),
            "ram_used_peak_mb": peak("ram_used_mb"),
            "gpu_util_avg_pct": avg("gpu_util_pct"),
            "gpu_util_peak_pct": peak("gpu_util_pct"),
            "gpu_mem_peak_mb": peak("gpu_mem_used_mb"),
            "per_core_cpu": "UNAVAILABLE (aggregate GetSystemTimes only)",
            "unavailable": sorted(set(self.unavailable)),
        }

    def to_dict(self) -> dict:
        return {
            "summary": self.summary(),
            "series": [asdict(s) for s in self.samples],
        }
