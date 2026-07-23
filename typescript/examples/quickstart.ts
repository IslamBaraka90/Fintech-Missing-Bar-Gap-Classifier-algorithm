/**
 * Quickstart: diagnose a gap, classify a batch, and summarize a report.
 *
 * Run:  node --experimental-strip-types examples/quickstart.ts
 */

import { classifyRows, diagnoseGap, evidenceRow } from "../src/classifier.ts";
import { summarize } from "../src/report.ts";

// 1) Diagnose one slot from whatever evidence you have (unobserved -> unknown).
const row = evidenceRow({
  evidence_ids: ["CAL-2026", "HB-778", "SEQ-991"],
  session_status: "open",
  halt_status: "inactive",
  heartbeat_status: "lost", // positive feed-failure evidence
  sequence_status: "gap",
});
const diag = diagnoseGap(row);
console.log("one gap :", diag.classification, "-", diag.reason);

// 2) Classify a batch (each input merged with its diagnosis).
const rows = [
  evidenceRow({ evidence_ids: ["CAL-CLOSED"], session_status: "closed" }),
  evidenceRow({ evidence_ids: ["HALT-42"], session_status: "open", halt_status: "active" }),
  row,
];
for (const r of classifyRows(rows)) console.log("  ->", r.classification);

// 3) Roll a window up into a data-quality report.
console.log("report  :", summarize(rows));
