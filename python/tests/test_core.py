"""Exactness and contract tests for the gap classifier.

The 15-case shared fixture covers every terminal, unknown, and conflict branch;
both language suites assert the same ``expected_classification`` for each — the
cross-language parity anchor.
"""

import json
from pathlib import Path

import pytest

from fintech_gap_classifier import (
    CLASSES,
    GapClassifierError,
    classify_gap,
    classify_rows,
    diagnose_gap,
    evidence_row,
)

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "gap_cases.json").read_text())
CASES = FIXTURE["rows"]


@pytest.mark.parametrize("case", CASES, ids=[c["case_id"] for c in CASES])
def test_every_fixture_case_classifies_as_expected(case):
    assert classify_gap(case) == case["expected_classification"]


def test_all_eight_classes_are_exercised():
    produced = {classify_gap(c) for c in CASES}
    assert produced == CLASSES  # the fixture hits every terminal class


def test_diagnosis_carries_audit_trail():
    outage = next(c for c in CASES if c["expected_classification"] == "feed_outage")
    diag = diagnose_gap(outage)
    assert diag["decisive_layer"] == "transport"
    assert diag["evidence_ids"] == outage["evidence_ids"]
    assert "reason" in diag and diag["reason"]


def test_non_independent_activity_warns():
    # activity looks like no_trades but on the SAME failed path -> unknown + warning.
    row = evidence_row(
        evidence_ids=["SAME-FEED"],
        session_status="open",
        halt_status="inactive",
        heartbeat_status="healthy",
        sequence_status="continuous",
        activity_status="no_trades",
        activity_independent=False,
    )
    diag = diagnose_gap(row)
    assert diag["classification"] == "unknown"
    assert diag["warnings"]


def test_ladder_stops_at_stronger_unknown():
    # session unknown must stop before halt/transport/activity are considered.
    row = evidence_row(evidence_ids=["X"], session_status="unknown", halt_status="active")
    assert diagnose_gap(row)["classification"] == "unknown"


def test_classify_rows_merges_input_and_diagnosis():
    merged = classify_rows(CASES)
    assert len(merged) == len(CASES)
    assert merged[0]["case_id"] == CASES[0]["case_id"]  # original fields preserved
    assert "classification" in merged[0]


def test_evidence_row_defaults_to_unknown():
    row = evidence_row(evidence_ids=["only-id"])
    assert row["session_status"] == "unknown" and row["bar_state"] == "absent"
    assert diagnose_gap(row)["classification"] == "unknown"


@pytest.mark.parametrize(
    "mutate",
    [
        {"bar_state": "maybe"},
        {"session_status": "half-open"},
        {"activity_independent": "yes"},
        {"evidence_ids": []},
        {"evidence_ids": [""]},
    ],
)
def test_rejects_invalid_rows(mutate):
    row = evidence_row(evidence_ids=["id"])
    row.update(mutate)
    with pytest.raises(GapClassifierError):
        diagnose_gap(row)


def test_missing_field_raises():
    row = evidence_row(evidence_ids=["id"])
    del row["halt_status"]
    with pytest.raises(GapClassifierError):
        diagnose_gap(row)
