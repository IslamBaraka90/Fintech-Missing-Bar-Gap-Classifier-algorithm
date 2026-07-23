import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { test } from "node:test";

import {
  CLASSES,
  GapClassifierError,
  classifyGap,
  classifyRows,
  diagnoseGap,
  evidenceRow,
  type GapClass,
  type GapRow,
} from "../src/classifier.ts";

const FIXTURE = JSON.parse(
  readFileSync(fileURLToPath(new URL("./fixtures/gap_cases.json", import.meta.url)), "utf8"),
);
const CASES: Array<GapRow & { case_id: string; expected_classification: GapClass }> = FIXTURE.rows;

test("every fixture case classifies as expected", () => {
  for (const c of CASES) {
    assert.equal(classifyGap(c), c.expected_classification, c.case_id);
  }
});

test("all eight classes are exercised by the fixture", () => {
  const produced = new Set(CASES.map((c) => classifyGap(c)));
  assert.equal(produced.size, CLASSES.size);
  for (const cls of CLASSES) assert.ok(produced.has(cls), cls);
});

test("diagnosis carries an audit trail", () => {
  const outage = CASES.find((c) => c.expected_classification === "feed_outage")!;
  const diag = diagnoseGap(outage);
  assert.equal(diag.decisive_layer, "transport");
  assert.deepEqual(diag.evidence_ids, outage.evidence_ids);
});

test("non-independent activity warns and is unknown", () => {
  const row = evidenceRow({
    evidence_ids: ["SAME-FEED"],
    session_status: "open",
    halt_status: "inactive",
    heartbeat_status: "healthy",
    sequence_status: "continuous",
    activity_status: "no_trades",
    activity_independent: false,
  });
  const diag = diagnoseGap(row);
  assert.equal(diag.classification, "unknown");
  assert.ok(diag.warnings.length > 0);
});

test("ladder stops at a stronger unknown", () => {
  const row = evidenceRow({ evidence_ids: ["X"], session_status: "unknown", halt_status: "active" });
  assert.equal(classifyGap(row), "unknown");
});

test("classifyRows merges input and diagnosis", () => {
  const merged = classifyRows(CASES);
  assert.equal(merged.length, CASES.length);
  assert.equal(merged[0].case_id, CASES[0].case_id);
  assert.ok("classification" in merged[0]);
});

test("evidenceRow defaults to unknown", () => {
  const row = evidenceRow({ evidence_ids: ["only-id"] });
  assert.equal(row.session_status, "unknown");
  assert.equal(row.bar_state, "absent");
  assert.equal(classifyGap(row), "unknown");
});

test("rejects invalid rows", () => {
  const bad: Array<Partial<GapRow>> = [
    { bar_state: "maybe" as GapRow["bar_state"] },
    { session_status: "half-open" as GapRow["session_status"] },
    { activity_independent: "yes" as unknown as boolean },
    { evidence_ids: [] },
    { evidence_ids: [""] },
  ];
  for (const mutate of bad) {
    const row = { ...evidenceRow({ evidence_ids: ["id"] }), ...mutate } as GapRow;
    assert.throws(() => diagnoseGap(row), GapClassifierError);
  }
});
