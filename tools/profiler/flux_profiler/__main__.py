"""Profiler session composition and CLI."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

from .frames import FrameMetrics, load_frametimes_csv
from .presentmon import capture, find_presentmon
from .system import SystemSampler


@dataclass
class ProfileSession:
    label: str
    started_at: str
    frametimes: dict
    frame_meta: dict
    system: dict
    notes: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def _pid_by_name(name: str) -> Optional[int]:
    try:
        import subprocess
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {name}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        for line in out.splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) >= 2 and parts[0].lower() == name.lower():
                return int(parts[1])
    except Exception:
        return None
    return None


def run_session(label: str, duration_s: float, frametime_csv: Optional[str],
                pid: Optional[int], process_name: str, capture_live: bool,
                warmup: float, out: Optional[str], gpu: bool) -> ProfileSession:
    notes: list[str] = []
    resolved_pid = pid
    if resolved_pid is None and process_name:
        resolved_pid = _pid_by_name(process_name)

    csv_path = frametime_csv
    frame_meta: dict = {}

    sampler = SystemSampler(pid=resolved_pid, interval=1.0, gpu=gpu)
    sampler.__enter__()
    try:
        if capture_live and csv_path is None:
            csv_path = str(Path("benchmarks/results/raw") / f"{label}-{int(time.time())}.csv")
            cap = capture(process_name, duration_s, csv_path)
            notes.append(cap.note)
            if not cap.available:
                csv_path = None
        elif frametime_csv is None:
            # Monitor-only session: sample system for `duration_s`.
            time.sleep(max(0.0, duration_s))
    finally:
        sampler.__exit__(None, None, None)

    if csv_path:
        metrics, frame_meta = load_frametimes_csv(csv_path, warmup_seconds=warmup)
        frametimes = metrics.to_dict()
    else:
        frametimes = {}
        if not any("PresentMon" in n for n in notes):
            notes.append(
                "No frametime source. Use --frametime-csv or --capture with PresentMon; "
                "system metrics are still recorded."
            )
        notes.append("FRAME_TIMES: UNAVAILABLE")

    return ProfileSession(
        label=label,
        started_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        frametimes=frametimes,
        frame_meta=frame_meta,
        system=sampler.to_dict(),
        notes=notes,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="flux-profiler", description="Frame-time + system profiler")
    sub = p.add_subparsers(dest="cmd", required=True)

    fr = sub.add_parser("frames", help="Compute metrics from a frametime CSV")
    fr.add_argument("csv", type=Path)
    fr.add_argument("--warmup", type=float, default=0.0)
    fr.add_argument("--json", action="store_true")

    mon = sub.add_parser("monitor", help="Sample CPU/RAM/GPU for a process")
    mon.add_argument("--pid", type=int)
    mon.add_argument("--name", default="DayZ_x64.exe")
    mon.add_argument("--duration", type=float, default=30.0)
    mon.add_argument("--interval", type=float, default=1.0)
    mon.add_argument("--no-gpu", action="store_true")
    mon.add_argument("--json", action="store_true")

    ses = sub.add_parser("session", help="Full session: system sampling + frametimes")
    ses.add_argument("--label", required=True)
    ses.add_argument("--duration", type=float, default=60.0)
    ses.add_argument("--frametime-csv", type=Path)
    ses.add_argument("--pid", type=int)
    ses.add_argument("--name", default="DayZ_x64.exe")
    ses.add_argument("--capture", action="store_true", help="Capture with PresentMon")
    ses.add_argument("--warmup", type=float, default=5.0)
    ses.add_argument("--out", type=Path)
    ses.add_argument("--no-gpu", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = build_parser().parse_args(argv)

    if args.cmd == "frames":
        metrics, meta = load_frametimes_csv(args.csv, warmup_seconds=args.warmup)
        payload = {"metrics": metrics.to_dict(), "meta": meta}
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"frames={metrics.frames} avg={metrics.avg_fps:.1f} "
                  f"1%low={metrics.p1_low_fps:.1f} p99={metrics.p99_frametime_ms:.1f}ms")
        return 0

    if args.cmd == "monitor":
        with SystemSampler(pid=args.pid, interval=args.interval, gpu=not args.no_gpu) as s:
            time.sleep(args.duration)
        payload = s.to_dict()
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(json.dumps(payload["summary"], indent=2))
        return 0

    if args.cmd == "session":
        session = run_session(
            label=args.label, duration_s=args.duration,
            frametime_csv=str(args.frametime_csv) if args.frametime_csv else None,
            pid=args.pid, process_name=args.name, capture_live=args.capture,
            warmup=args.warmup, out=str(args.out) if args.out else None,
            gpu=not args.no_gpu,
        )
        payload = session.to_dict()
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            print(f"session written: {args.out}")
        else:
            print(json.dumps(payload, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
