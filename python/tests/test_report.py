"""Tests for the data-quality summary report."""

import json
from pathlib import Path

from fintech_gap_classifier import classify_rows, summarize

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "gap_cases.json").read_text())
CASES = FIXTURE["rows"]


def test_summarize_totals_match_fixture():
    report = summarize(CASES)
    assert report["total"] == len(CASES)
    assert sum(report["counts"].values()) == len(CASES)


def test_summarize_accepts_raw_or_diagnosed():
    raw = summarize(CASES)
    diagnosed = summarize(classify_rows(CASES))
    assert raw["counts"] == diagnosed["counts"]


def test_rollups_partition_the_total():
    report = summarize(CASES)
    assert report["actionable"] + report["inconclusive"] + report["benign"] == report["total"]


def test_needs_review_flags_inconclusive_only():
    report = summarize(CASES)
    for index in report["needs_review"]:
        assert CASES[index]["expected_classification"] in {"unknown", "conflicting_evidence"}
    # The fixture has 5 unknown + 4 conflicting = 9 inconclusive cases.
    assert report["inconclusive"] == 9
    assert len(report["needs_review"]) == 9


def test_actionable_counts_real_failures():
    report = summarize(CASES)
    # exactly one feed_outage + one bar_builder_error in the fixture.
    assert report["actionable"] == 2
