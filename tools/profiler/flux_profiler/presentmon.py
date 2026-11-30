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
import time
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

    # PresentMon 2.x uses `--` long options; 1.x used `-`. Try 2.x first.
    base = [
        exe,
        "--process_name", process_name,
        "--output_file", str(output_csv),
    ]
    attempts = [
        base + ["--capture_time", str(int(duration_s))],
        base + ["--terminate_after_timed", str(int(duration_s))],
    ]
    last_error = ""
    for cmd in attempts:
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=duration_s + 30)
            if output_csv.is_file() and output_csv.stat().st_size > 0:
                return CaptureResult(True, str(output_csv), cmd,
                                     f"captured {duration_s:.0f}s for {process_name}")
            last_error = (proc.stderr or proc.stdout or "").strip()[-500:]
        except (OSError, subprocess.TimeoutExpired) as exc:
            last_error = str(exc)

    return CaptureResult(
        available=False,
        csv_path=None,
        command=attempts[-1],
        note=f"PresentMon failed to produce a CSV: {last_error or 'unknown error'}",
    )
