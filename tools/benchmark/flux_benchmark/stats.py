"""Statistics for A/B benchmark comparison (stdlib only).

Every comparison reports uncertainty. A delta whose 95% bootstrap CI crosses
zero is labelled INCONCLUSIVE, never "a win".
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def median(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    n = len(s)
    mid = n // 2
    return s[mid] if n % 2 else 0.5 * (s[mid - 1] + s[mid])


def stdev(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def bootstrap_ci(values: Sequence[float], stat: Callable[[Sequence[float]], float] = mean,
                 n_boot: int = 5000, alpha: float = 0.05, seed: int = 12345
                 ) -> tuple[float, float]:
    if not values:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(values)
    stats = []
    for _ in range(n_boot):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        stats.append(stat(sample))
    stats.sort()
    lo = stats[int((alpha / 2) * n_boot)]
    hi = stats[int((1 - alpha / 2) * n_boot) - 1]
    return (lo, hi)


def bootstrap_diff_ci(a: Sequence[float], b: Sequence[float], n_boot: int = 5000,
                      alpha: float = 0.05, seed: int = 12345) -> tuple[float, float]:
    """CI for mean(b) - mean(a) by independent resampling."""
    if not a or not b:
        return (0.0, 0.0)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        sa = [a[rng.randrange(len(a))] for _ in range(len(a))]
        sb = [b[rng.randrange(len(b))] for _ in range(len(b))]
        diffs.append(mean(sb) - mean(sa))
    diffs.sort()
    lo = diffs[int((alpha / 2) * n_boot)]
    hi = diffs[int((1 - alpha / 2) * n_boot) - 1]
    return (lo, hi)


def _rankdata(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def mann_whitney_u(a: Sequence[float], b: Sequence[float]) -> dict:
    """Two-sided Mann-Whitney U with normal approximation (tie-corrected)."""
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return {"u": 0.0, "z": 0.0, "p": 1.0, "note": "empty sample"}
    combined = list(a) + list(b)
    ranks = _rankdata(combined)
    r1 = sum(ranks[:n1])
    u1 = r1 - n1 * (n1 + 1) / 2.0
    u = min(u1, n1 * n2 - u1)
    mu = n1 * n2 / 2.0

    # Tie correction.
    from collections import Counter
    counts = Counter(combined)
    tie_term = sum(t ** 3 - t for t in counts.values() if t > 1)
    n = n1 + n2
    sigma = math.sqrt((n1 * n2 / 12.0) * ((n + 1) - tie_term / (n * (n - 1)))) if n > 1 else 0.0
    if sigma == 0:
        return {"u": u, "z": 0.0, "p": 1.0, "note": "zero variance"}
    z = (u1 - mu) / sigma
    # Normal CDF via erf.
    p = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(z) / math.sqrt(2.0))))
    return {"u": u, "z": round(z, 4), "p": round(p, 6), "note": "normal approximation"}


def cliffs_delta(a: Sequence[float], b: Sequence[float]) -> float:
    """Probability that a random value from b exceeds one from a, minus reverse."""
    if not a or not b:
        return 0.0
    gt = eq = 0
    for x in b:
        for y in a:
            if x > y:
                gt += 1
            elif x == y:
                eq += 1
    return (gt - (len(a) * len(b) - gt - eq)) / (len(a) * len(b))


def cohens_d(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) < 2 or len(b) < 2:
        return 0.0
    pooled = math.sqrt(((len(a) - 1) * stdev(a) ** 2 + (len(b) - 1) * stdev(b) ** 2)
                       / (len(a) + len(b) - 2))
    return (mean(b) - mean(a)) / pooled if pooled else 0.0


def abba_schedule(runs: int, modes: Sequence[str] = ("A", "B")) -> list[str]:
    """Alternating A/B with a B,A return leg to cancel drift."""
    if len(modes) != 2:
        raise ValueError("abba_schedule supports exactly two modes")
    a, b = modes
    out: list[str] = []
    for _ in range(runs):
        out.extend([a, b])
        out.extend([b, a])
    return out


@dataclass(slots=True)
class MetricComparison:
    metric: str
    baseline_mean: float
    treatment_mean: float
    delta_abs: float
    delta_pct: float
    ci_low: float
    ci_high: float
    p_value: float
    effect_size: float
    verdict: str

    def to_dict(self) -> dict:
        return {
            "metric": self.metric,
            "baseline_mean": round(self.baseline_mean, 3),
            "treatment_mean": round(self.treatment_mean, 3),
            "delta_abs": round(self.delta_abs, 3),
            "delta_pct": round(self.delta_pct, 2),
            "ci95": [round(self.ci_low, 3), round(self.ci_high, 3)],
            "p_value": self.p_value,
            "effect_size": round(self.effect_size, 3),
            "verdict": self.verdict,
        }


def compare_series(metric: str, baseline: Sequence[float], treatment: Sequence[float],
                   higher_is_better: bool = True) -> MetricComparison:
    bm, tm = mean(baseline), mean(treatment)
    delta = tm - bm
    pct = (delta / bm * 100.0) if bm else 0.0

    if len(baseline) >= 2 and len(treatment) >= 2:
        lo, hi = bootstrap_diff_ci(baseline, treatment)
        p = mann_whitney_u(baseline, treatment)["p"]
        d = cohens_d(baseline, treatment)
    else:
        # Single-run deltas cannot be tested. Still show them, marked honestly.
        lo, hi = delta, delta
        p = 1.0
        d = 0.0

    if len(baseline) < 2 or len(treatment) < 2:
        verdict = "INCONCLUSIVE (need >=2 runs per arm for statistics)"
    elif lo <= 0.0 <= hi:
        verdict = "INCONCLUSIVE (95% CI crosses zero)"
    elif (delta > 0) == higher_is_better:
        verdict = "IMPROVED (CI excludes zero)"
    else:
        verdict = "REGRESSED (CI excludes zero)"

    return MetricComparison(metric, bm, tm, delta, pct, lo, hi, p, d, verdict)


def summarize_runs(run_metrics: Sequence[dict]) -> dict:
    """Aggregate per-run metric dicts into mean/median/stdev per metric."""
    if not run_metrics:
        return {}
    keys = [k for k in run_metrics[0] if isinstance(run_metrics[0][k], (int, float))]
    out = {}
    for k in keys:
        vals = [float(r[k]) for r in run_metrics if k in r]
        if not vals:
            continue
        lo, hi = bootstrap_ci(vals, n_boot=2000)
        out[k] = {
            "mean": round(mean(vals), 3),
            "median": round(median(vals), 3),
            "stdev": round(stdev(vals), 3),
            "ci95": [round(lo, 3), round(hi, 3)],
            "n": len(vals),
        }
    return out
