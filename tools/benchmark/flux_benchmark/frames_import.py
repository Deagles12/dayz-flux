"""Bridge to the profiler's frame-time loader.

The analyzer, profiler and benchmark are separate installable tools but share
one repository. Importing the profiler by path keeps `pip install` of any one
tool independent while avoiding a second CSV parser.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_PROFILER_DIR = Path(__file__).resolve().parents[2] / "profiler"
if str(_PROFILER_DIR) not in sys.path:
    sys.path.insert(0, str(_PROFILER_DIR))

from flux_profiler.frames import FrameMetrics, load_frametimes_csv  # noqa: E402


@dataclass
class Loaded:
    metrics: FrameMetrics
    meta: dict[str, Any]


def load_metrics(path: str | Path, warmup: float = 0.0) -> Loaded:
    metrics, meta = load_frametimes_csv(path, warmup_seconds=warmup)
    return Loaded(metrics, meta)
