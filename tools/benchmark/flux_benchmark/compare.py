"""A/B comparison report generation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .stats import compare_series, summarize_runs, abba_schedule
from .frames_import import load_metrics  # re-exported helper


METRICS = [
    ("avg_fps", "Average FPS", True),
    ("p1_low_fps", "1% low FPS", True),
    ("p01_low_fps", "0.1% low FPS", True),
    ("p99_frametime_ms", "P99 frametime (ms)", False),
    ("p999_frametime_ms", "P99.9 frametime (ms)", False),
    ("stutter_50_per_min", "Frames > 50 ms per minute", False),
    ("stutter_100_per_min", "Frames > 100 ms per minute", False),
]


def _per_run(metrics) -> dict:
    minutes = max(1e-9, metrics.duration_s / 60.0)
    d = metrics.to_dict()
    d["stutter_50_per_min"] = round(d["stutter_50"] / minutes, 2)
    d["stutter_100_per_min"] = round(d["stutter_100"] / minutes, 2)
    return d


@dataclass
class ComparisonReport:
    label_a: str
    label_b: str
    runs_a: int
    runs_b: int
    metrics: list[dict]
    aggregate_a: dict
    aggregate_b: dict
    sources_a: list[str]
    sources_b: list[str]
    warnings: list[str]

    def to_dict(self) -> dict:
        return {
            "label_a": self.label_a,
            "label_b": self.label_b,
            "runs_a": self.runs_a,
            "runs_b": self.runs_b,
            "sources_a": self.sources_a,
            "sources_b": self.sources_b,
            "metrics": self.metrics,
            "aggregate_a": self.aggregate_a,
            "aggregate_b": self.aggregate_b,
            "warnings": self.warnings,
        }


def compare_csvs(a_csvs: Sequence[str | Path], b_csvs: Sequence[str | Path],
                 label_a: str = "A (baseline)", label_b: str = "B (treatment)",
                 warmup: float = 5.0) -> ComparisonReport:
    warnings: list[str] = []
    runs_a = [_per_run(load_metrics(p, warmup).metrics) for p in a_csvs]
    runs_b = [_per_run(load_metrics(p, warmup).metrics) for p in b_csvs]

    if len(runs_a) < 2 or len(runs_b) < 2:
        warnings.append(
            "Fewer than 2 runs in an arm: statistical verdicts are INCONCLUSIVE by "
            "construction. Repeat the scenario >=5 times per arm for a real claim."
        )

    metrics_out = []
    for key, label, higher_better in METRICS:
        a_vals = [float(r[key]) for r in runs_a if key in r]
        b_vals = [float(r[key]) for r in runs_b if key in r]
        if not a_vals or not b_vals:
            continue
        cmp = compare_series(key, a_vals, b_vals, higher_better)
        row = cmp.to_dict()
        row["label"] = label
        metrics_out.append(row)

    return ComparisonReport(
        label_a=label_a,
        label_b=label_b,
        runs_a=len(runs_a),
        runs_b=len(runs_b),
        metrics=metrics_out,
        aggregate_a=summarize_runs(runs_a),
        aggregate_b=summarize_runs(runs_b),
        sources_a=[str(p) for p in a_csvs],
        sources_b=[str(p) for p in b_csvs],
        warnings=warnings,
    )


def render_markdown(report: ComparisonReport, scenario: str | None = None) -> str:
    lines = [
        "# Benchmark Comparison",
        "",
        f"- A: **{report.label_a}** — {report.runs_a} run(s)",
        f"- B: **{report.label_b}** — {report.runs_b} run(s)",
    ]
    if scenario:
        lines.append(f"- Scenario: `{scenario}`")
    lines += [
        "",
        "| Metric | A mean | B mean | Δ abs | Δ % | 95% CI (B−A) | p | Effect (d) | Verdict |",
        "|---|---:|---:|---:|---:|---|---:|---:|---|",
    ]
    for m in report.metrics:
        lines.append(
            f"| {m['label']} | {m['baseline_mean']:.2f} | {m['treatment_mean']:.2f} | "
            f"{m['delta_abs']:+.2f} | {m['delta_pct']:+.2f}% | "
            f"[{m['ci95'][0]:+.2f}, {m['ci95'][1]:+.2f}] | {m['p_value']:.4f} | "
            f"{m['effect_size']:+.2f} | {m['verdict']} |"
        )
    lines += [
        "",
        "## Method",
        "",
        "- Frametimes are loaded per run and warm-up frames are discarded before metrics.",
        "- `1% low` = `1000 / mean(slowest 1% of frametimes)`; `0.1% low` uses the slowest 0.1%.",
        "- Confidence intervals are percentile bootstrap (5000 resamples, seed 12345).",
        "- p-values are two-sided Mann–Whitney U (normal approximation, tie-corrected).",
        "- A metric is only `IMPROVED` when the 95% CI excludes zero **and** ≥2 runs exist per arm.",
        "",
        "## Honesty",
        "",
        "- This report proves nothing about a module until the A and B arms were produced "
        "from the same machine, build, graphics settings, map location, time of day and "
        "weather, with warm-up and ABBA ordering.",
        "- If a row says `INCONCLUSIVE`, the optimization is **not** verified.",
    ]
    if report.warnings:
        lines += ["", "## Warnings", ""] + [f"- {w}" for w in report.warnings]
    return "\n".join(lines)


def manifest_template(runs: int = 5) -> dict:
    return {
        "schema": "flux.benchmark.manifest/1",
        "note": "Fill in CSV paths per arm. Order follows ABBA by default.",
        "order": abba_schedule(runs),
        "arms": {
            "A": {"label": "Vanilla DayZ", "csv": []},
            "B": {"label": "DayZ + Flux", "csv": []},
        },
        "constants": {
            "build": "1.30.164.423",
            "resolution": "1920x1080",
            "graphics_preset": "custom (record exact values)",
            "map": "chernarusplus",
            "position": "record x,z and camera yaw/pitch",
            "time_of_day": "record world hour",
            "weather": "clear",
            "warmup_seconds": 5,
        },
    }
