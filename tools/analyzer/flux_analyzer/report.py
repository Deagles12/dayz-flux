"""Markdown report rendering for the analyzer."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

BANNER = (
    "> **Generated file — do not hand-edit.** Regenerate with "
    "`python tools/analyzer/run_analyzer.py --root P:\\scripts --out reports/analysis`.\n"
    "> Every row is a *candidate*, not a confirmed bottleneck: `runtime_status` is "
    "`NOT_RUN` until an A/B benchmark records it.\n"
)


def _md_escape(text: str, limit: int = 160) -> str:
    text = (text or "").replace("|", "\\|").replace("\n", " ").strip()
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text


def render_candidates_md(summary: dict, rows: list[dict], top: int = 250) -> str:
    stats = summary["stats"]
    lines: list[str] = []
    lines.append("# Optimization Candidates\n")
    lines.append(BANNER)
    lines.append(f"- Analysis version: `{summary['analysis_version']}`")
    lines.append(f"- Root: `{summary['root']}`")
    lines.append(f"- Generated: `{summary['generated_at']}`")
    lines.append(
        f"- Corpus: **{stats['files']:,} files**, **{stats['lines']:,} lines**, "
        f"**{stats['classes']:,} classes**, **{stats['methods']:,} methods**, "
        f"**{stats['loops']:,} loops**"
    )
    lines.append(f"- Findings: **{summary['total_findings']:,}** "
                 f"({', '.join(f'{k}: {v}' for k, v in sorted(summary['by_band'].items()))})")
    lines.append("")

    lines.append("## Method\n")
    lines.append(
        "Files are lexed (comments/strings stripped), turned into a brace/block tree, "
        "then every class and method is tested against the rule catalogue. A finding "
        "records the exact file/line, the enclosing class/method, whether it is inside "
        "a loop or a per-frame engine callback, and a priority score:\n"
    )
    lines.append("```")
    lines.append("raw   = impact × frequency_weight × (1 + log2(1 + count)) / (effort × risk)")
    lines.append("score = 100 × sqrt(raw / max_raw)   # 0..100 across this corpus")
    lines.append("band  = P0 (≥80) | P1 (≥60) | P2 (≥40) | P3 (<40)")
    lines.append("```\n")
    lines.append(
        "`frequency_weight` is 3.0 for methods the engine calls per frame, 2.2 inside "
        "loops, else 1.0. This is a *triage* heuristic; it does not prove latency.\n"
    )

    lines.append("## Findings by rule\n")
    lines.append("| Rule | Category | Severity | Occurrences | Peak score |")
    lines.append("|---|---|---|---:|---:|")
    for r in summary["by_rule"]:
        lines.append(
            f"| `{r['rule_id']}` {_md_escape(r['rule'], 70)} | {r['category']} | "
            f"{r['severity']} | {r['occurrences']:,} | {r['max_score']:.1f} |"
        )
    lines.append("")

    lines.append("## Coverage by module\n")
    lines.append("| Module | Findings |")
    lines.append("|---|---:|")
    for mod, count in sorted(summary["by_module"].items(), key=lambda kv: -kv[1]):
        lines.append(f"| `{mod}` | {count:,} |")
    lines.append("")

    lines.append(f"## Top {min(top, len(rows))} candidates\n")
    lines.append(
        "| Rank | ID | Score | Rule | Location | Class::Method | Why | Suggested fix |"
    )
    lines.append("|---:|---|---:|---|---|---|---|---|")
    for rank, row in enumerate(rows[:top], 1):
        loc = f"`{row['file']}:{row['line']}`"
        owner = f"`{row['class']}::{row['method']}`" if row["class"] else f"`{row['method']}`"
        lines.append(
            f"| {rank} | `{row['id']}` | {row['score']:.1f} | `{row['rule_id']}` | "
            f"{loc} | {owner} | {_md_escape(row['description'], 110)} | "
            f"{_md_escape(row['suggestion'], 110)} |"
        )
    lines.append("")

    lines.append("## Honest limitations\n")
    lines.append(
        "- Detection is static. A `GetGame()` in a loop over 2 elements may be cheaper "
        "than the state needed to hoist it; the benchmark decides.\n"
        "- Vanilla code is often deliberately written for readability or for a cold path "
        "that happens to sit in a hot method. Context is required before patching.\n"
        "- `runtime_status` stays `NOT_RUN` until `experiments/<ID>.json` holds a "
        "baseline and a treatment measurement.\n"
        "- No finding claims a percentage win. The project's target numbers "
        "(+15–25% avg FPS, +20–30% 1% low) are goals, not results.\n"
    )
    return "\n".join(lines)


def render_summary_md(summary: dict) -> str:
    stats = summary["stats"]
    lines = [
        "# Flux Analysis Summary",
        "",
        f"- Generated: `{summary['generated_at']}`",
        f"- Root: `{summary['root']}`",
        f"- Duration: {summary['duration_seconds']} s",
        f"- Files: {stats['files']:,} | Lines: {stats['lines']:,} | "
        f"Classes: {stats['classes']:,} | Methods: {stats['methods']:,} | Loops: {stats['loops']:,}",
        f"- Findings: {summary['total_findings']:,}",
        "",
        "## Bands",
        "",
    ]
    for band, count in sorted(summary["by_band"].items()):
        lines.append(f"- {band}: {count:,}")
    lines += ["", "## Categories", ""]
    for cat, count in sorted(summary["by_category"].items(), key=lambda kv: -kv[1]):
        lines.append(f"- {cat}: {count:,}")
    lines += ["", "## Tracked symbol usage", ""]
    for sym, count in sorted(summary["symbol_counts"].items(), key=lambda kv: -kv[1]):
        lines.append(f"- `{sym}`: {count:,}")
    if summary["errors"]:
        lines += ["", "## Errors", ""]
        lines += [f"- {e}" for e in summary["errors"]]
    return "\n".join(lines)


def render_engine_map_md(summary: dict, class_rows: list[dict]) -> str:
    """A coarse engine map: top classes by method count, modded class list, bases."""
    by_base: dict[str, int] = {}
    modded = [c for c in class_rows if c["modded"]]
    for c in class_rows:
        base = c["base"] or "(none)"
        by_base[base] = by_base.get(base, 0) + 1
    top = sorted(class_rows, key=lambda c: c["methods"], reverse=True)[:40]

    lines = [
        "# Vanilla Engine Map (generated)",
        "",
        f"Corpus: {summary['stats']['files']:,} files, "
        f"{summary['stats']['classes']:,} classes.",
        "",
        "## Largest classes by method count",
        "",
        "| Class | Base | Methods | File |",
        "|---|---|---:|---|",
    ]
    for c in top:
        lines.append(f"| `{c['name']}` | `{c['base'] or '-'}` | {c['methods']} | `{c['file']}` |")

    lines += ["", "## Most-derived bases (inheritance hubs)", "", "| Base | Subclasses |", "|---|---:|"]
    for base, count in sorted(by_base.items(), key=lambda kv: -kv[1])[:30]:
        lines.append(f"| `{base}` | {count} |")

    lines += ["", "## `modded class` overrides declared in vanilla", ""]
    if modded:
        for c in modded[:50]:
            lines.append(f"- `{c['name']}` (base `{c['base'] or '-'}`) — `{c['file']}:{c['line']}`")
    else:
        lines.append("_None in the analyzed tree._")

    lines += [
        "",
        "## How to extend this map",
        "",
        "The analyzer stores a full class index in `class_index.json`. Per-callsite "
        "dependency and client/server flow maps are the next v0.1 deliverable "
        "(see `docs/NEXT_TASKS.md`).",
    ]
    return "\n".join(lines)
