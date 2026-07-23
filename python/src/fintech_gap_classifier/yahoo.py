"""Yahoo Finance use-case: find and classify missing daily bars (network-optional).

A missing-bar classifier is only interesting against a feed that actually has
gaps — and daily Yahoo Finance data has plenty (weekends, exchange holidays).
This module turns a series of *present* trading dates into gap diagnoses:

1. :func:`missing_weekday_dates` finds weekdays with no bar between the first and
   last present date (weekends are never "expected", so they are not gaps).
2. :func:`classify_daily_gaps` builds a conservative evidence row for each missing
   weekday — ``session_status="closed"`` when the date is a known holiday, else
   ``"open"`` with everything else ``unknown`` — and runs the classifier. Honest
   result: holidays classify as ``closed_session``; an unexplained missing weekday
   is ``unknown`` (end-of-day data cannot tell a halt from an outage).

``load_dates`` / :func:`fetch_dates` read the dates offline / live respectively.
The committed fixtures are synthetic and merely mimic the Yahoo schema.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from .core import diagnose_gap, evidence_row

__all__ = [
    "load_dates",
    "fetch_dates",
    "missing_weekday_dates",
    "classify_daily_gaps",
    "classify_yahoo_gaps",
]

_DATE = "Date"


def _rows_from_csv(path: str | Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_dates(source: Any, *, column: str = _DATE) -> list[str]:
    """Return the ISO (YYYY-MM-DD) dates from a Yahoo-schema source (offline).

    ``source`` may be a CSV path or a pandas ``DataFrame`` (whose index or a
    ``Date`` column holds the dates).
    """
    if hasattr(source, "columns") and hasattr(source, "__getitem__"):
        if column in getattr(source, "columns", []):
            values = source[column].tolist()
        else:  # fall back to the index
            values = list(source.index)
        return [str(value)[:10] for value in values]

    return [row[column][:10] for row in _rows_from_csv(source)]


def fetch_dates(symbol: str, *, period: str = "6mo", interval: str = "1d") -> list[str]:
    """Download live daily dates from Yahoo Finance via ``yfinance`` (lazy import).

    Install with ``pip install "fintech-missing-bar-gap-classifier[yahoo]"``.
    """
    try:
        import yfinance  # type: ignore
    except ModuleNotFoundError as error:  # pragma: no cover - env dependent
        raise ModuleNotFoundError(
            "fetch_dates requires the optional 'yfinance' dependency. "
            'Install it with: pip install "fintech-missing-bar-gap-classifier[yahoo]"'
        ) from error

    frame = yfinance.download(symbol, period=period, interval=interval, progress=False)
    return [str(value)[:10] for value in frame.index]


def missing_weekday_dates(
    present_dates: Iterable[str],
    *,
    holidays: Iterable[str] = (),
) -> list[str]:
    """Return the weekday dates with no bar, between the first and last present.

    Weekends (Saturday/Sunday) are never expected for a daily equities feed, so
    they are excluded. ``holidays`` does not change *which* dates are missing —
    it is used by :func:`classify_daily_gaps` to explain them.
    """
    present = sorted({d[:10] for d in present_dates})
    if len(present) < 2:
        return []
    present_set = set(present)
    start = date.fromisoformat(present[0])
    end = date.fromisoformat(present[-1])
    missing: list[str] = []
    cursor = start
    while cursor <= end:
        iso = cursor.isoformat()
        if cursor.weekday() < 5 and iso not in present_set:  # Mon–Fri only
            missing.append(iso)
        cursor += timedelta(days=1)
    return missing


def classify_daily_gaps(
    present_dates: Iterable[str],
    *,
    holidays: Iterable[str] = (),
) -> list[dict[str, Any]]:
    """Diagnose every missing weekday bar in a daily series.

    Each result is ``{"date": iso, **diagnosis}``. A holiday date classifies as
    ``closed_session``; any other missing weekday is ``unknown`` — the classifier
    refuses to guess a halt or outage from date information alone.
    """
    holiday_set = {h[:10] for h in holidays}
    results: list[dict[str, Any]] = []
    for iso in missing_weekday_dates(present_dates, holidays=holiday_set):
        is_holiday = iso in holiday_set
        row = evidence_row(
            evidence_ids=[f"CAL-{iso}"] + ([f"HOLIDAY-{iso}"] if is_holiday else []),
            session_status="closed" if is_holiday else "open",
        )
        results.append({"date": iso, **diagnose_gap(row)})
    return results


def classify_yahoo_gaps(
    source: Any,
    *,
    holidays: Iterable[str] = (),
    column: str = _DATE,
) -> list[dict[str, Any]]:
    """Convenience: load dates from a Yahoo source and classify its missing bars."""
    return classify_daily_gaps(load_dates(source, column=column), holidays=holidays)
