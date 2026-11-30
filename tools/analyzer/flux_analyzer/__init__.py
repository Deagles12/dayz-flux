"""Flux Analyzer — static hot-path analysis for DayZ Enforce Script."""

from .analyzer import ANALYSIS_VERSION, analyze_files, discover, score_findings, summarize

__all__ = [
    "ANALYSIS_VERSION",
    "analyze_files",
    "discover",
    "score_findings",
    "summarize",
]
__version__ = "0.1.0"
