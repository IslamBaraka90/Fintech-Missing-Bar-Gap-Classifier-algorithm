"""Conservative, evidence-aware diagnosis of missing time bars.

Faithful to the reference algorithm published at The Fintech Builder (topic
``D01-F04-A01``). Given per-slot evidence, :func:`diagnose_gap` walks an ordered
**evidence ladder** — bar → session → market state → transport → activity →
construction — and returns a class plus an audit trail. The ladder is
deliberately conservative: *unknown* or *conflicting* evidence at a stronger
layer stops evaluation of weaker explanations, so absent evidence is never
silently turned into a confident answer.

The eight terminal classes:
``present, closed_session, expected_halt, feed_outage, inactive,
bar_builder_error, unknown, conflicting_evidence``.
"""

from __future__ import annotations

from typing import Any, Iterable

__all__ = [
    "GapClassifierError",
    "CLASSES",
    "ALLOWED",
    "evidence_row",
    "diagnose_gap",
    "classify_gap",
    "classify_rows",
]


class GapClassifierError(ValueError):
    """Raised when an evidence row violates the classifier's input contract.

    Subclasses :class:`ValueError` so existing ``except ValueError`` handlers
    keep working.
    """


CLASSES = {
    "present",
    "closed_session",
    "expected_halt",
    "feed_outage",
    "inactive",
    "bar_builder_error",
    "unknown",
    "conflicting_evidence",
}

ALLOWED = {
    "bar_state": {"present", "absent", "unknown"},
    "session_status": {"open", "closed", "unknown", "conflicting"},
    "halt_status": {"active", "inactive", "unknown", "conflicting"},
    "heartbeat_status": {"healthy", "lost", "unknown", "conflicting"},
    "sequence_status": {"continuous", "gap", "unknown", "conflicting"},
    "activity_status": {"trades", "no_trades", "unknown", "conflicting"},
}


def evidence_row(
    *,
    evidence_ids: list[str],
    bar_state: str = "absent",
    session_status: str = "unknown",
    halt_status: str = "unknown",
    heartbeat_status: str = "unknown",
    sequence_status: str = "unknown",
    activity_status: str = "unknown",
    activity_independent: bool = False,
    **extra: Any,
) -> dict[str, Any]:
    """Build a valid evidence row, defaulting unobserved layers to ``unknown``.

    A convenience so callers do not have to spell out every field when they only
    know a couple of them — the safe default for anything unobserved is
    ``unknown``, which the ladder treats conservatively.
    """
    return {
        "bar_state": bar_state,
        "session_status": session_status,
        "halt_status": halt_status,
        "heartbeat_status": heartbeat_status,
        "sequence_status": sequence_status,
        "activity_status": activity_status,
        "activity_independent": activity_independent,
        "evidence_ids": list(evidence_ids),
        **extra,
    }


def _validate(row: dict[str, Any]) -> None:
    required = set(ALLOWED) | {"activity_independent", "evidence_ids"}
    missing = required.difference(row)
    if missing:
        raise GapClassifierError(f"missing fields: {sorted(missing)}")

    for field, allowed in ALLOWED.items():
        if row[field] not in allowed:
            raise GapClassifierError(f"{field} must be one of {sorted(allowed)}")
    if type(row["activity_independent"]) is not bool:
        raise GapClassifierError("activity_independent must be a boolean")
    evidence_ids = row["evidence_ids"]
    if (
        not isinstance(evidence_ids, list)
        or not evidence_ids
        or not all(isinstance(value, str) and value.strip() for value in evidence_ids)
    ):
        raise GapClassifierError("evidence_ids must be a non-empty list of strings")


def _result(
    classification: str,
    decisive_layer: str,
    reason: str,
    row: dict[str, Any],
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "classification": classification,
        "decisive_layer": decisive_layer,
        "reason": reason,
        "evidence_ids": list(row["evidence_ids"]),
        "warnings": warnings or [],
    }


def diagnose_gap(row: dict[str, Any]) -> dict[str, Any]:
    """Diagnose one slot without converting absent evidence into certainty.

    Returns a dict with ``classification``, ``decisive_layer``, ``reason``,
    ``evidence_ids``, and ``warnings``.
    """
    _validate(row)

    if row["bar_state"] == "present":
        return _result("present", "bar", "A validated bar is materialized.", row)
    if row["bar_state"] == "unknown":
        return _result("unknown", "bar", "Bar presence has not been established.", row)

    session = row["session_status"]
    if session == "conflicting":
        return _result("conflicting_evidence", "session", "Calendar sources disagree about whether the slot belongs to a session.", row)
    if session == "unknown":
        return _result("unknown", "session", "Session membership is unavailable.", row)
    if session == "closed":
        return _result("closed_session", "session", "Authoritative session evidence excludes this slot.", row)

    halt = row["halt_status"]
    if halt == "conflicting":
        return _result("conflicting_evidence", "market_state", "Market-status sources disagree about an active halt.", row)
    if halt == "unknown":
        return _result("unknown", "market_state", "Halt state is not known.", row)
    if halt == "active":
        return _result("expected_halt", "market_state", "An authoritative halt interval covers the missing slot.", row)

    heartbeat = row["heartbeat_status"]
    sequence = row["sequence_status"]
    if "conflicting" in {heartbeat, sequence}:
        return _result("conflicting_evidence", "transport", "Transport-health evidence conflicts.", row)
    if heartbeat == "lost" or sequence == "gap":
        return _result("feed_outage", "transport", "A lost heartbeat or sequenced-message gap is positive feed-failure evidence.", row)
    if "unknown" in {heartbeat, sequence}:
        return _result("unknown", "transport", "Feed continuity is not fully observed.", row)

    activity = row["activity_status"]
    if activity == "conflicting":
        return _result("conflicting_evidence", "activity", "Activity sources disagree about whether trades occurred.", row)
    if activity == "unknown":
        return _result("unknown", "activity", "Trade activity is not known.", row)
    if not row["activity_independent"]:
        return _result(
            "unknown",
            "activity",
            "Activity evidence is not independent of the missing bar path.",
            row,
            ["Do not use the failed path to prove that no trades occurred."],
        )
    if activity == "no_trades":
        return _result("inactive", "activity", "Independent activity evidence reports no trades in a healthy, open interval.", row)
    return _result("bar_builder_error", "construction", "Independent trade evidence exists, but the expected bar is absent.", row)


def classify_gap(row: dict[str, Any]) -> str:
    """Return only the class for callers that do not need the audit record."""
    return str(diagnose_gap(row)["classification"])


def classify_rows(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Classify many rows, returning each input merged with its diagnosis."""
    return [{**row, **diagnose_gap(row)} for row in rows]
