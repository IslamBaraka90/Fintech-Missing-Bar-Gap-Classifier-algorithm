"""Yahoo Finance demo: scan a daily series for missing bars and classify them.

    python examples/yahoo_finance_demo.py            # offline fixture (has a holiday gap)
    python examples/yahoo_finance_demo.py AAPL       # live (needs: pip install "...[yahoo]")
"""

import sys
from pathlib import Path

from fintech_gap_classifier import classify_daily_gaps, fetch_dates, load_dates, summarize

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "synthetic_yahoo_ohlcv.csv"
# A tiny US-holiday calendar so known closures classify as closed_session.
HOLIDAYS = ["2026-01-19"]  # Martin Luther King Jr. Day


def main() -> None:
    if len(sys.argv) > 1:
        symbol = sys.argv[1]
        print(f"Downloading {symbol} from Yahoo Finance...")
        dates = fetch_dates(symbol, period="6mo", interval="1d")
        label = f"{symbol} (live)"
    else:
        dates = load_dates(FIXTURE)
        label = "synthetic fixture (offline)"

    gaps = classify_daily_gaps(dates, holidays=HOLIDAYS)
    print(f"{label}: {len(dates)} bars, {len(gaps)} missing-weekday gap(s)")
    for gap in gaps:
        print(f"  {gap['date']}: {gap['classification']} — {gap['reason']}")
    print("summary:", summarize(gaps))


if __name__ == "__main__":
    main()
