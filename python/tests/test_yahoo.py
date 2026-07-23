"""Yahoo Finance use-case: find and classify missing daily bars.

Offline by default (a synthetic Yahoo-schema fixture that contains a real
calendar gap: 2026-01-19, a Monday holiday). Live path behind ``-m live``.

    pytest              # offline
    pytest -m live      # also run the live Yahoo Finance download
"""

from pathlib import Path

import pytest

from fintech_gap_classifier import (
    classify_daily_gaps,
    classify_yahoo_gaps,
    load_dates,
    missing_weekday_dates,
    summarize,
)

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_yahoo_ohlcv.csv"
HOLIDAY = "2026-01-19"  # a Monday with no bar in the fixture


def test_load_dates_reads_the_date_column():
    dates = load_dates(FIXTURE)
    assert len(dates) == 20
    assert dates[0] == "2026-01-05"
    assert HOLIDAY not in dates  # the gap


def test_finds_the_single_missing_weekday():
    dates = load_dates(FIXTURE)
    assert missing_weekday_dates(dates) == [HOLIDAY]


def test_weekends_are_not_gaps():
    # Fri -> Mon with nothing missing in between should report no gaps.
    assert missing_weekday_dates(["2026-01-16", "2026-01-20", "2026-01-21"]) == [HOLIDAY]
    assert missing_weekday_dates(["2026-01-16", "2026-01-19", "2026-01-20"]) == []


def test_unexplained_gap_is_unknown():
    result = classify_yahoo_gaps(FIXTURE)  # no holiday calendar supplied
    assert len(result) == 1
    assert result[0]["date"] == HOLIDAY
    assert result[0]["classification"] == "unknown"


def test_holiday_gap_is_closed_session():
    result = classify_yahoo_gaps(FIXTURE, holidays=[HOLIDAY])
    assert result[0]["classification"] == "closed_session"
    assert result[0]["decisive_layer"] == "session"


def test_summary_over_daily_gaps():
    report = summarize(classify_daily_gaps(load_dates(FIXTURE), holidays=[HOLIDAY]))
    assert report["total"] == 1
    assert report["benign"] == 1 and report["inconclusive"] == 0


@pytest.mark.live
def test_live_yahoo_gap_scan_smoke():
    pytest.importorskip("yfinance")
    from fintech_gap_classifier import fetch_dates

    dates = fetch_dates("AAPL", period="3mo", interval="1d")
    assert len(dates) > 20
    # US market holidays will show up as unexplained (unknown) weekday gaps.
    gaps = classify_daily_gaps(dates)
    assert all(g["classification"] in {"unknown", "closed_session"} for g in gaps)
