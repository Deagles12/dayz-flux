"""CLI for Flux Benchmark."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .compare import compare_abba, compare_csvs, manifest_template, render_markdown
from .frames_import import load_metrics
from .stats import abba_schedule


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _collect(pattern: Path) -> list[Path]:
    if pattern.is_dir():
        return sorted(pattern.glob("*.csv"))
    return [pattern]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="flux-benchmark", description="A/B benchmark tooling")
    sub = p.add_subparsers(dest="cmd", required=True)

    cmp = sub.add_parser("compare", help="Compare A and B frame-time CSVs")
    cmp.add_argument("--a", nargs="+", required=True, type=Path,
                     help="Baseline CSVs, profiler JSON files or CSV directories")
    cmp.add_argument("--b", nargs="+", required=True, type=Path,
                     help="Treatment CSVs, profiler JSON files or CSV directories")
    cmp.add_argument("--label-a", default="A (baseline)")
    cmp.add_argument("--label-b", default="B (treatment)")
    cmp.add_argument("--scenario", default=None)
    cmp.add_argument("--warmup", type=float, default=5.0)
    cmp.add_argument("--out", type=Path)
    cmp.add_argument("--json", action="store_true")

    abba = sub.add_parser("abba", help="Compare complete numbered profiler sessions")
    abba.add_argument("directory", type=Path)
    abba.add_argument("--cycles", type=int, default=3)
    abba.add_argument("--warmup", type=float, default=5.0)
    abba.add_argument("--scenario", required=True)
    abba.add_argument("--json", action="store_true")

    sch = sub.add_parser("schedule", help="Print an ABBA run order")
    sch.add_argument("--runs", type=int, default=5)

    man = sub.add_parser("manifest", help="Write a manifest template")
    man.add_argument("--runs", type=int, default=5)
    man.add_argument("--out", type=Path)

    one = sub.add_parser("metrics", help="Metrics for a single CSV")
    one.add_argument("csv", type=Path)
    one.add_argument("--warmup", type=float, default=0.0)

    sc = sub.add_parser("scenarios", help="List scenario profiles")
    return p


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = build_parser().parse_args(argv)

    if args.cmd == "schedule":
        for i, mode in enumerate(abba_schedule(args.runs), 1):
            print(f"{i:2d}  {mode}")
        return 0

    if args.cmd == "manifest":
        payload = manifest_template(args.runs)
        text = json.dumps(payload, indent=2)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
            print(f"manifest written: {args.out}")
        else:
            print(text)
        return 0

    if args.cmd == "metrics":
        m = load_metrics(args.csv, args.warmup)
        print(json.dumps({"metrics": m.metrics.to_dict(), "meta": m.meta}, indent=2))
        return 0

    if args.cmd == "scenarios":
        scen_dir = _repo_root() / "benchmarks" / "scenarios"
        files = sorted(scen_dir.glob("*.json")) + sorted(scen_dir.glob("**/*.json"))
        seen = set()
        for f in files:
            if f in seen:
                continue
            seen.add(f)
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            print(f"{data.get('id', f.stem):<28} {data.get('name', '')}")
        return 0

    if args.cmd == "abba":
        try:
            report = compare_abba(args.directory, args.cycles, args.warmup)
        except (ValueError, OSError) as exc:
            sys.stderr.write(f"error: {exc}\n")
            return 2
        print(json.dumps(report.to_dict(), indent=2) if args.json
              else render_markdown(report, args.scenario))
        return 0

    if args.cmd == "compare":
        a_csvs: list[Path] = []
        b_csvs: list[Path] = []
        for group, dest in ((args.a, a_csvs), (args.b, b_csvs)):
            for p in group:
                dest.extend(_collect(p))
        if not a_csvs or not b_csvs:
            sys.stderr.write("error: no CSVs found for one of the arms\n")
            return 2
        try:
            report = compare_csvs(a_csvs, b_csvs, args.label_a, args.label_b, args.warmup)
        except (ValueError, OSError) as exc:
            sys.stderr.write(f"error: {exc}\n")
            return 2
        md = render_markdown(report, args.scenario)

        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            if args.out.suffix.lower() == ".json":
                args.out.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
            else:
                args.out.write_text(md, encoding="utf-8")
            print(f"report written: {args.out}")
        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        elif not args.out:
            print(md)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
