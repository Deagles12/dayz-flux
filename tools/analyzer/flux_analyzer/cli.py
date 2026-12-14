"""Command-line entry point for the Flux Analyzer."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .analyzer import (
    ANALYSIS_VERSION,
    AnalysisResult,
    analyze_files,
    discover,
    score_findings,
    summarize,
    write_csv,
    write_json,
)
from .report import render_candidates_md, render_engine_map_md, render_summary_md

CATEGORIES = ("runtime", "memory", "inventory", "ui", "effects", "audio", "architecture")


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def default_vanilla_root() -> Path | None:
    env = os.environ.get("DAYZ_VANILLA_ROOT")
    if env and Path(env).is_dir():
        return Path(env)
    p = Path("P:/scripts")
    if p.is_dir():
        return p
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flux-analyzer",
        description="Static analysis of Enforce Script for client hot paths.",
    )
    parser.add_argument("--root", type=Path, default=None,
                        help="Vanilla scripts root (default: P:\\scripts or DAYZ_VANILLA_ROOT)")
    parser.add_argument("--include", type=Path, action="append", default=[],
                        help="Additional script tree to analyze (repeatable, e.g. a mod)")
    parser.add_argument("--exclude", action="append", default=[],
                        help="Substring of relative paths to skip (repeatable)")
    parser.add_argument("--out", type=Path, default=None,
                        help="Output directory (default: reports/analysis)")
    parser.add_argument("--target", action="append", choices=CATEGORIES + ("all",), default=[],
                        help="Only keep findings in these categories (repeatable)")
    parser.add_argument("--top", type=int, default=250, help="Rows in the Markdown top table")
    parser.add_argument("--docs", type=Path, default=None,
                        help="Where to write docs/OPTIMIZATION_CANDIDATES.md "
                             "(default: <repo>/docs/OPTIMIZATION_CANDIDATES.md)")
    parser.add_argument("--no-docs", action="store_true", help="Do not write the docs registry")
    parser.add_argument("--json", action="store_true", help="Print the summary JSON to stdout")
    parser.add_argument("--quiet", action="store_true")
    return parser


def _progress(done: int, total: int) -> None:
    pct = 100.0 * done / max(1, total)
    sys.stderr.write(f"\r  parsed {done:,}/{total:,} files ({pct:5.1f}%)")
    sys.stderr.flush()


def run(args: argparse.Namespace) -> int:
    root = args.root or default_vanilla_root()
    if root is None or not Path(root).is_dir():
        sys.stderr.write(
            "error: vanilla scripts root not found.\n"
            "Pass --root <dir> or set DAYZ_VANILLA_ROOT. P:\\scripts is the usual path.\n"
        )
        return 2
    root = Path(root)

    out = args.out or (_repo_root() / "reports" / "analysis")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)

    files = discover(root, excludes=args.exclude)
    extra_files: list[tuple[Path, str]] = []
    for inc in args.include:
        inc = Path(inc)
        if not inc.is_dir():
            sys.stderr.write(f"warning: --include {inc} is not a directory; skipped\n")
            continue
        extra_files.extend(discover(inc, excludes=args.exclude))

    if not files and not extra_files:
        sys.stderr.write(f"error: no script files found under {root}\n")
        return 2

    if not args.quiet:
        sys.stderr.write(f"Flux Analyzer {ANALYSIS_VERSION}\n")
        sys.stderr.write(f"  root: {root}\n")
        sys.stderr.write(f"  files: {len(files) + len(extra_files):,}\n")

    result: AnalysisResult = analyze_files(
        list(files) + extra_files, root,
        progress=None if args.quiet else _progress,
    )
    if not args.quiet:
        sys.stderr.write("\n")

    rows = score_findings(result)

    if args.target and "all" not in args.target:
        wanted = set(args.target)
        rows = [r for r in rows if r["category"] in wanted]

    summary = summarize(rows, result)

    write_json(out / "findings.json", [r for r in rows])
    write_csv(out / "findings.csv", rows)
    write_json(out / "summary.json", summary)
    write_json(out / "class_index.json", result.classes)
    (out / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")

    docs_path = args.docs
    if docs_path is None and not args.no_docs:
        docs_path = _repo_root() / "docs" / "OPTIMIZATION_CANDIDATES.md"
    if docs_path is not None:
        docs_path = Path(docs_path)
        docs_path.parent.mkdir(parents=True, exist_ok=True)
        docs_path.write_text(render_candidates_md(summary, rows, top=args.top), encoding="utf-8")

    engine_map = _repo_root() / "research" / "engine-map" / "vanilla-engine-map.md"
    if not args.no_docs:
        engine_map.parent.mkdir(parents=True, exist_ok=True)
        engine_map.write_text(render_engine_map_md(summary, result.classes), encoding="utf-8")

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    elif not args.quiet:
        print(f"findings: {summary['total_findings']:,}")
        print("bands: " + ", ".join(f"{k}={v}" for k, v in sorted(summary["by_band"].items())))
        print(f"output:  {out}")
        if docs_path is not None:
            print(f"docs:    {docs_path}")
        if not args.no_docs:
            print(f"map:     {engine_map}")
        if summary["by_rule"]:
            print("\ntop rules by occurrence:")
            for r in summary["by_rule"][:10]:
                print(f"  {r['rule_id']:<10} {r['occurrences']:>6}  {r['rule']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
