# Fintech Missing-Bar Gap Classifier

> A canonical, well-specified, **cross-language (Python + TypeScript)** reference
> implementation of a **conservative, evidence-aware classifier for missing time
> bars** — it explains *why* a bar is absent (closed session, expected halt, feed
> outage, inactivity, bar-builder error) instead of silently filling or dropping
> it. Ships a data-quality summary report and a Yahoo Finance gap scanner.

<p>
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-blue">
  <img alt="TypeScript" src="https://img.shields.io/badge/typescript-5.7%2B-3178c6">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green">
  <img alt="Tests" src="https://img.shields.io/badge/tests-38%20py%20%2F%2019%20ts-brightgreen">
</p>

**📖 Full article (canonical):** **[Missing-Bar Gap Classifier — The Fintech Builder](https://thefintechbuilder.com/market-data-engineering/data-quality/missing-bar-gap-classifier/)**

This repository is the runnable, production-oriented companion to that article.
The article teaches the concept; this repo is the code you install and build on.

🧭 **Browse all algorithms:** [Awesome FinTech Algorithms](https://github.com/IslamBaraka90/Fintech-Algorithms-Awesome) — the full index of the library.
🗂️ **This algorithm's domain:** [Market Data Engineering](https://thefintechbuilder.com/domains/market-data-engineering/) › **Data Quality**

| | |
|---|---|
| **Catalog topic** | `D01-F04-A01` |
| **Domain** | D01 — Market Data Engineering |
| **Family** | D01-F04 — Data Quality |
| **Difficulty** | 2 / 5 |
| **Languages** | Python, TypeScript |

---

## Table of contents

- [What it does](#what-it-does)
- [The evidence ladder](#the-evidence-ladder)
- [The eight classes](#the-eight-classes)
- [Why this implementation](#why-this-implementation)
- [Install](#install)
- [Quickstart](#quickstart)
- [Data-quality reports](#data-quality-reports)
- [Scanning real data (Yahoo Finance)](#scanning-real-data-yahoo-finance)
- [Input contract](#input-contract)
- [API reference](#api-reference)
- [Testing](#testing)
- [Related algorithms](#related-algorithms)
- [License](#license)

---

## What it does

A gap in a bar series — a minute with no candle, a day with no row — is not one
thing. It might be a **closed session** (benign), an **expected halt** (benign),
a **feed outage** (page someone), a genuinely **inactive** interval, or a
**bar-builder error** (fix the pipeline). Treating them all the same — forward
filling, dropping, or alerting on everything — is how bad data and false alarms
get into a system.

This classifier takes the **evidence** you have about a missing slot and returns
a **class plus an audit trail**. Crucially, it is *conservative*: when the
evidence is missing or contradictory, it says **`unknown`** or
**`conflicting_evidence`** rather than guessing.

## The evidence ladder

Diagnosis walks layers in order of authority and stops at the first decisive one:

```
bar ──▶ session ──▶ market state ──▶ transport ──▶ activity ──▶ construction
present?   open?        halted?      heartbeat/seq?  trades?     bar absent w/ trades?
```

If a **stronger** layer is `unknown` or `conflicting`, evaluation stops there —
you can't conclude "feed outage" if you don't even know whether the market was
open. That single rule is what keeps the classifier honest.

## The eight classes

| Class | Meaning | Rollup |
|---|---|---|
| `present` | a validated bar exists | benign |
| `closed_session` | the slot is outside a trading session | benign |
| `expected_halt` | an authoritative halt covers the slot | benign |
| `inactive` | open & healthy, but independent evidence shows no trades | benign |
| `feed_outage` | lost heartbeat or sequence gap — real transport failure | **actionable** |
| `bar_builder_error` | independent trades exist but the bar is missing | **actionable** |
| `unknown` | evidence insufficient to decide | inconclusive |
| `conflicting_evidence` | sources disagree at a decisive layer | inconclusive |

## Why this implementation

- **Faithful, branch-complete ladder** — the 15-case shared fixture exercises
  every terminal, unknown, and conflict branch; both language suites assert the
  same class for each (cross-language parity).
- **Audit trail, not just a label** — every diagnosis carries the
  `decisive_layer`, a human `reason`, the `evidence_ids`, and any `warnings`.
- **Conservative by construction** — unknown/conflicting evidence at a stronger
  layer halts the ladder; independence of activity evidence is required before
  concluding `inactive`.
- **A data-quality report** (`summarize`) — roll a window of gaps into counts,
  actionable/inconclusive/benign totals, and a `needs_review` list.
- **A real-data gap scanner** (`classify_daily_gaps`) — find missing weekday bars
  in a Yahoo Finance series and classify them against a holiday calendar.

## Install

**Python**

```bash
pip install fintech-missing-bar-gap-classifier                # core, zero dependencies
pip install "fintech-missing-bar-gap-classifier[yahoo]"       # + live Yahoo Finance
```

**TypeScript / JavaScript (Node ≥ 20)**

```bash
npm install fintech-missing-bar-gap-classifier
npm install yahoo-finance2                                    # optional, for live Yahoo Finance
```

## Quickstart

**Python**

```python
from fintech_gap_classifier import diagnose_gap, evidence_row

row = evidence_row(
    evidence_ids=["CAL-2026", "HB-778", "SEQ-991"],
    session_status="open", halt_status="inactive",
    heartbeat_status="lost", sequence_status="gap",   # positive feed-failure evidence
)
diagnose_gap(row)
# {'classification': 'feed_outage', 'decisive_layer': 'transport',
#  'reason': 'A lost heartbeat or sequenced-message gap is positive feed-failure evidence.', ...}
```

**TypeScript**

```ts
import { diagnoseGap, evidenceRow } from "fintech-missing-bar-gap-classifier";

diagnoseGap(evidenceRow({
  evidence_ids: ["CAL-2026", "HB-778", "SEQ-991"],
  session_status: "open", halt_status: "inactive",
  heartbeat_status: "lost", sequence_status: "gap",
})).classification; // "feed_outage"
```

`evidence_row` / `evidenceRow` defaults every unobserved layer to `unknown`, so
you only specify what you actually know — and the ladder treats the rest safely.

## Data-quality reports

Operating a feed means asking about a *window*, not one slot:

```python
from fintech_gap_classifier import summarize

summarize(rows)   # rows may be raw evidence or already-diagnosed records
# {'total': 15, 'counts': {...}, 'actionable': 2, 'inconclusive': 9,
#  'benign': 4, 'needs_review': [6, 7, 8, 9, 10, 11, 12, 13, 14]}
```

`actionable` (feed outages + builder errors) is what you page on; `needs_review`
(unknown + conflicting) is what you route to a human; `benign` is expected.

## Scanning real data (Yahoo Finance)

A missing-bar classifier earns its keep against a feed with real gaps. Daily
Yahoo data has them (weekends, holidays). Kept off the test path so CI never
flakes — offline tests use a synthetic fixture that contains a real holiday gap.

```python
from fintech_gap_classifier import classify_yahoo_gaps

# Offline (a CSV of dates), with a small holiday calendar:
classify_yahoo_gaps("prices.csv", holidays=["2026-01-19"])
# [{'date': '2026-01-19', 'classification': 'closed_session', ...}]

# Without the holiday, the same missing Monday is honestly 'unknown' —
# end-of-day data cannot tell a halt from an outage.
```

Weekends are never counted as gaps (a daily equities feed has no weekend bars);
only missing **weekdays** between the first and last present date are diagnosed.

```python
from fintech_gap_classifier import fetch_dates, classify_daily_gaps  # live path
dates = fetch_dates("AAPL", period="6mo")           # needs the [yahoo] extra
classify_daily_gaps(dates, holidays=["2026-01-19", "2026-02-16"])
```

> **Data note:** the committed fixtures are synthetic and exist only to exercise
> the load → classify path. They are not real market observations.

## Input contract

Each evidence row must carry these fields (build them with `evidence_row`):

| Field | Allowed values |
|---|---|
| `bar_state` | `present`, `absent`, `unknown` |
| `session_status` | `open`, `closed`, `unknown`, `conflicting` |
| `halt_status` | `active`, `inactive`, `unknown`, `conflicting` |
| `heartbeat_status` | `healthy`, `lost`, `unknown`, `conflicting` |
| `sequence_status` | `continuous`, `gap`, `unknown`, `conflicting` |
| `activity_status` | `trades`, `no_trades`, `unknown`, `conflicting` |
| `activity_independent` | boolean — is the activity evidence independent of the failed bar path? |
| `evidence_ids` | non-empty list of source identifiers (the audit trail) |

Invalid or missing fields raise `GapClassifierError`.

## API reference

| Purpose | Python | TypeScript |
|---|---|---|
| Diagnose one slot | `diagnose_gap(row)` | `diagnoseGap(row)` |
| Class only | `classify_gap(row)` | `classifyGap(row)` |
| Classify many | `classify_rows(rows)` | `classifyRows(rows)` |
| Build a row | `evidence_row(...)` | `evidenceRow({...})` |
| Window report | `summarize(items)` | `summarize(items)` |
| Missing weekdays | `missing_weekday_dates(dates)` | `missingWeekdayDates(dates)` |
| Classify a daily series | `classify_daily_gaps(dates, holidays=…)` | `classifyDailyGaps(dates, {holidays})` |
| Yahoo (offline / live) | `load_dates` / `fetch_dates` | `loadDates` / `fetchDates` |
| Errors | `GapClassifierError` | `GapClassifierError` |

## Testing

**Python** (38 tests; live Yahoo test deselected by default)

```bash
cd python && pip install -e ".[dev]" && pytest
```

**TypeScript** (19 tests, zero runtime dependencies)

```bash
cd typescript && npm install && npm test && npm run build
```

## Related algorithms

- `D01-F04-A02` — Feed Latency Monitor (another Data-Quality guard)
- `D01-F01` — Bar Construction (what produces the bars whose gaps this classifies)
- `D01-F03` — Time Synchronization (interpolation & calendar alignment)

Full index: **[Awesome FinTech Algorithms](https://github.com/IslamBaraka90/Fintech-Algorithms-Awesome)**.

## License

[MIT](./LICENSE) © The Fintech Builder. Part of the
[100 FinTech Algorithms](https://thefintechbuilder.com) library.
