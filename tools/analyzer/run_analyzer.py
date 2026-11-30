#!/usr/bin/env python
"""Convenience entry point: `python tools/analyzer/run_analyzer.py ...`."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flux_analyzer.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
