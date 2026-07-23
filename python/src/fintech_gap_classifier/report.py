"""Aggregate many gap diagnoses into a data-quality report.

Classifying one slot answers "why is this bar missing?". Operating a feed needs
the next question: "across this window, how many gaps are benign, how many are
real failures, and which ones still need a human?" :func:`summarize` answers that
in one pass, and it is deliberately explicit about which classes are *actionable*
versus *inconclusive*.
"""

from __future__ import annotations

from typing import Any, Iterable

from .core import CLASSES, diagnose_gap

__all__ = ["ACTIONABLE", "INCONCLUSIVE", "BENIGN", "summarize"]

# Real problems an operator should page on / open a ticket for.
ACTIONABLE = {"feed_outage", "bar_builder_error"}
# Not a confident answer — needs more evidence or a human.
INCONCLUSIVE = {"unknown", "conflicting_evidence"}
# Expected, explainable absences.
BENIGN = {"present", "closed_session", "expected_halt", "inactive"}


def _classification(item: dict[str, Any]) -> str:
    """Accept either a raw evidence row or an already-diagnosed record."""
    if "classification" in item:
        return str(item["classification"])
    return str(diagnose_gap(item)["classification"])


def summarize(items: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Return counts per class plus actionable / inconclusive / benign rollups.

    ``items`` may be raw evidence rows (they will be diagnosed) or records that
    already carry a ``classification`` (e.g. the output of
    :func:`~fintech_gap_classifier.core.classify_rows`). ``needs_review`` lists
    the indices whose class is inconclusive, so a caller can route just those to
    a human.
    """
    counts = {name: 0 for name in sorted(CLASSES)}
    needs_review: list[int] = []
    total = 0
    for index, item in enumerate(items):
        classification = _classification(item)
        counts[classification] = counts.get(classification, 0) + 1
        total += 1
        if classification in INCONCLUSIVE:
            needs_review.append(index)

    return {
        "total": total,
        "counts": counts,
        "actionable": sum(counts[name] for name in ACTIONABLE),
        "inconclusive": sum(counts[name] for name in INCONCLUSIVE),
        "benign": sum(counts[name] for name in BENIGN),
        "needs_review": needs_review,
    }
