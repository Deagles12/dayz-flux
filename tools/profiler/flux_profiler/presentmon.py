"""PresentMon integration (optional external tool).

DayZ does not expose frame times to Enforce Script. Accurate average/1%/0.1%
FPS requires an external ETW consumer. PresentMon is that consumer; this module
locates it, drives a capture, and leaves the resulting CSV to `frames.py`.

If PresentMon is absent we do **not** fabricate frame times. The profiler
returns an explicit ``UNAVAILABLE`` status with install guidance.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class CaptureResult:
    available: bool
    csv_path: Optional[str]
    command: list[str]
    note: str


def find_presentmon() -> Optional[str]:
    env = os.environ.get("PRESENTMON_PATH")
    if env and Path(env).is_file():
        return env
    exe = shutil.which("PresentMon") or shutil.which("presentmon")
    if exe:
        return exe
    candidates = [
        Path(r"C:\Program Files\PresentMon\PresentMon.exe"),
        Path(r"C:\Program Files (x86)\PresentMon\PresentMon.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "PresentMon" / "PresentMon.exe",
    ]
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def capture(process_name: str, duration_s: float, output_csv: str | Path,
            presentmon: Optional[str] = None) -> CaptureResult:
    exe = presentmon or find_presentmon()
    if not exe:
        return CaptureResult(
            available=False,
            csv_path=None,
            command=[],
            note=(
                "PresentMon not found. Install it from "
                "https://github.com/GameTechDev/PresentMon/releases or set "
                "PRESENTMON_PATH. Flux will not invent frame times."
            ),
        )

    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    if output_csv.exists():
        return CaptureResult(False, None, [], "Refusing to overwrite an existing capture")
    if not 1 <= duration_s < float("inf"):
        return CaptureResult(False, None, [], "Duration must be at least one second")
    cmd = [exe, "--process_name", process_name, "--output_file", str(output_csv),
           "--timed", str(int(duration_s)), "--terminate_after_timed"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=duration_s + 30)
        if proc.returncode == 0 and output_csv.is_file() and output_csv.stat().st_size > 0:
            return CaptureResult(True, str(output_csv), cmd,
                                 f"captured {int(duration_s)}s for {process_name}")
        error = (proc.stderr or proc.stdout or "").strip()[-500:]
    except (OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
    return CaptureResult(False, None, cmd, f"PresentMon failed: {error or 'no usable CSV'}")
