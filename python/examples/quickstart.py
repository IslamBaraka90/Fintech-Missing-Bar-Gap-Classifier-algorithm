"""Quickstart: diagnose a gap, classify a batch, and summarize a report.

Run:  python examples/quickstart.py
"""

from fintech_gap_classifier import classify_rows, diagnose_gap, evidence_row, summarize

# 1) Diagnose one slot from whatever evidence you have (unobserved -> unknown).
row = evidence_row(
    evidence_ids=["CAL-2026", "HB-778", "SEQ-991"],
    session_status="open",
    halt_status="inactive",
    heartbeat_status="lost",   # positive feed-failure evidence
    sequence_status="gap",
)
diag = diagnose_gap(row)
print("one gap :", diag["classification"], "-", diag["reason"])

# 2) Classify a batch (each input is merged with its diagnosis).
rows = [
    evidence_row(evidence_ids=["CAL-CLOSED"], session_status="closed"),
    evidence_row(evidence_ids=["HALT-42"], session_status="open", halt_status="active"),
    row,
]
for r in classify_rows(rows):
    print("  ->", r["classification"])

# 3) Roll a window up into a data-quality report.
print("report  :", summarize(rows))
