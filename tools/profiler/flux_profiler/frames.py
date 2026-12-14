"""Frame-time series and percentile metrics.

Definitions are explicit because "1% low" is ambiguous across tools:

- ``p1_low_fps``  : mean of the slowest 1% of frames, converted to FPS
                    (``1000 / mean(worst frametimes)``). This is the definition
                    used by PresentMon/CapFrameX dashboards.
- ``p01_low_fps`` : same for the slowest 0.1%.
- ``p99_frametime``: 99th percentile of frametimes by linear interpolation.
- ``stutter_33/50/100``: count of frames above 33.3 / 50 / 100 ms.

Nothing here touches the game process.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Optional


def percentile(sorted_values: list[float], q: float) -> float:
    """Linear-interpolation percentile. ``q`` in [0, 100]. Input must be sorted."""
    if not sorted_values:
        raise ValueError("percentile of empty sequence")
    if q <= 0:
        return sorted_values[0]
    if q >= 100:
        return sorted_values[-1]
    n = len(sorted_values)
    rank = (n - 1) * (q / 100.0)
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return sorted_values[lo]
    frac = rank - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def mean(values: Iterable[float]) -> float:
    vals = list(values)
    return sum(vals) / len(vals) if vals else 0.0


def stdev(values: Iterable[float]) -> float:
    vals = list(values)
    if len(vals) < 2:
        return 0.0
    m = mean(vals)
    var = sum((v - m) ** 2 for v in vals) / (len(vals) - 1)
    return math.sqrt(var)


@dataclass(slots=True)
class FrameMetrics:
    frames: int
    duration_s: float
    avg_fps: float
    median_fps: float
    p1_low_fps: float
    p01_low_fps: float
    avg_frametime_ms: float
    p50_frametime_ms: float
    p95_frametime_ms: float
    p99_frametime_ms: float
    p999_frametime_ms: float
    max_frametime_ms: float
    stutter_33: int
    stutter_50: int
    stutter_100: int
    frametime_cv: float
    warmup_seconds_discarded: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def compute_metrics(frametimes_ms: list[float], warmup_seconds: float = 0.0,
                    time_axis_s: Optional[list[float]] = None) -> FrameMetrics:
    if not math.isfinite(warmup_seconds) or warmup_seconds < 0:
        raise ValueError("invalid warmup")
    if not frametimes_ms:
        raise ValueError("no frames to analyze")

    discarded = 0
    if warmup_seconds > 0 and time_axis_s is not None and len(time_axis_s) == len(frametimes_ms):
        keep = [i for i, t in enumerate(time_axis_s) if t >= warmup_seconds]
        if not keep:
            raise ValueError("all frames were discarded by warmup")
        discarded = keep[0]
        frametimes_ms = [frametimes_ms[i] for i in keep]
    elif warmup_seconds > 0:
        # Fall back to a frame-count warmup using the median frame time.
        sorted_all = sorted(frametimes_ms)
        est_frame = percentile(sorted_all, 50) / 1000.0
        count = int(warmup_seconds / est_frame) if est_frame > 0 else 0
        discarded = min(count, len(frametimes_ms))
        frametimes_ms = frametimes_ms[discarded:]

    if not frametimes_ms:
        raise ValueError("all frames were discarded by warmup")

    ordered = sorted(frametimes_ms)
    n = len(ordered)
    fps = [1000.0 / ft for ft in frametimes_ms if ft > 0]

    worst_1 = ordered[max(0, n - max(1, int(math.ceil(n * 0.01)))):]
    worst_01 = ordered[max(0, n - max(1, int(math.ceil(n * 0.001)))):]

    return FrameMetrics(
        frames=n,
        duration_s=round(sum(frametimes_ms) / 1000.0, 3),
        avg_fps=round(mean(fps), 2),
        median_fps=round(1000.0 / percentile(ordered, 50), 2),
        p1_low_fps=round(1000.0 / mean(worst_1), 2) if mean(worst_1) > 0 else 0.0,
        p01_low_fps=round(1000.0 / mean(worst_01), 2) if mean(worst_01) > 0 else 0.0,
        avg_frametime_ms=round(mean(frametimes_ms), 3),
        p50_frametime_ms=round(percentile(ordered, 50), 3),
        p95_frametime_ms=round(percentile(ordered, 95), 3),
        p99_frametime_ms=round(percentile(ordered, 99), 3),
        p999_frametime_ms=round(percentile(ordered, 99.9), 3),
        max_frametime_ms=round(ordered[-1], 3),
        stutter_33=sum(1 for ft in frametimes_ms if ft > 33.333),
        stutter_50=sum(1 for ft in frametimes_ms if ft > 50.0),
        stutter_100=sum(1 for ft in frametimes_ms if ft > 100.0),
        frametime_cv=round(stdev(frametimes_ms) / mean(frametimes_ms), 4) if mean(frametimes_ms) else 0.0,
        warmup_seconds_discarded=round(warmup_seconds, 3),
    )


# ---------------------------------------------------------------------------
# CSV ingestion
# ---------------------------------------------------------------------------

_FRAMETIME_COLUMNS = (
    "msbetweenpresents", "msbetweendisplaychange", "frametime_ms", "frametime",
    "frame_time_ms", "frametimems", "ftime", "ms", "cpu_frame_time",
)
_TIME_COLUMNS = ("timeinseconds", "time_seconds", "time", "timestamp")


def _norm(name: str) -> str:
    return name.strip().lower().replace(" ", "").replace("[", "").replace("]", "")


def load_frametimes_csv(path: str | Path, warmup_seconds: float = 0.0) -> tuple[FrameMetrics, dict]:
    """Load frametimes from PresentMon, CapFrameX or a simple CSV.

    Returns ``(metrics, metadata)``. Raises ValueError with a precise message if
    no frametime column can be identified, rather than silently returning empty
    data.
    """
    path = Path(path)
    with path.open("r", encoding="utf-8-sig", newline="", errors="replace") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        # PresentMon v2 is comma separated; some tools emit semicolons.
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
        reader = csv.DictReader(fh, delimiter=delimiter)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: empty CSV")
        mapping = {_norm(f): f for f in reader.fieldnames}

        ft_col = next((mapping[c] for c in _FRAMETIME_COLUMNS if c in mapping), None)
        time_col = next((mapping[c] for c in _TIME_COLUMNS if c in mapping), None)

        if ft_col is None:
            raise ValueError(
                f"{path}: no frametime column found. Columns: {reader.fieldnames}. "
                "Expected e.g. 'MsBetweenPresents' (PresentMon) or 'frametime_ms'."
            )

        frametimes: list[float] = []
        times: list[float] = []
        elapsed = 0.0
        first_time = None
        for row in reader:
            raw = (row.get(ft_col) or "").strip()
            if not raw:
                continue
            try:
                value = float(raw)
            except ValueError:
                continue
            if not math.isfinite(value) or value <= 0 or value > 10_000:  # drop pauses/alt-tab spikes
                continue
            frametimes.append(value)
            elapsed += value / 1000.0
            if time_col and row.get(time_col):
                try:
                    t = float(row[time_col])
                    if not math.isfinite(t):
                        raise ValueError("invalid timestamp")
                    if first_time is None:
                        first_time = t
                    times.append(t - first_time)
                except ValueError:
                    times.append(elapsed)
            else:
                times.append(elapsed)

    metrics = compute_metrics(
        frametimes, warmup_seconds=warmup_seconds,
        time_axis_s=times if time_col else None,
    )
    meta = {
        "source": str(path),
        "frametime_column": ft_col,
        "time_column": time_col,
        "rows_read": len(frametimes),
        "definition": "1% low = 1000/mean(slowest 1% frametimes)",
    }
    return metrics, meta
