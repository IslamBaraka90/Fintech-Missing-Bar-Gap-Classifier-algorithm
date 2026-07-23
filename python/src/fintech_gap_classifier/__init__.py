"""Fintech Missing-Bar Gap Classifier.

A small, well-specified, cross-language reference implementation of a
conservative, evidence-aware classifier for missing time bars: it explains *why*
a bar is absent (closed session, expected halt, feed outage, inactivity, bar
builder error) instead of silently filling or dropping it.

Companion article (canonical): https://thefintechbuilder.com/market-data-engineering/data-quality/missing-bar-gap-classifier/
Catalog topic id: D01-F04-A01  (Domain D01 — Market Data Engineering / Family D01-F04 — Data Quality)
"""

from __future__ import annotations

from .core import (
    ALLOWED,
    CLASSES,
    GapClassifierError,
    classify_gap,
    classify_rows,
    diagnose_gap,
    evidence_row,
)
from .report import ACTIONABLE, BENIGN, INCONCLUSIVE, summarize
from .yahoo import (
    classify_daily_gaps,
    classify_yahoo_gaps,
    fetch_dates,
    load_dates,
    missing_weekday_dates,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "GapClassifierError",
    "CLASSES",
    "ALLOWED",
    "evidence_row",
    "diagnose_gap",
    "classify_gap",
    "classify_rows",
    "summarize",
    "ACTIONABLE",
    "INCONCLUSIVE",
    "BENIGN",
    "load_dates",
    "fetch_dates",
    "missing_weekday_dates",
    "classify_daily_gaps",
    "classify_yahoo_gaps",
]
