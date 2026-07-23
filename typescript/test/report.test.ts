import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { test } from "node:test";

import { classifyRows, type GapRow } from "../src/classifier.ts";
import { summarize } from "../src/report.ts";

const FIXTURE = JSON.parse(
  readFileSync(fileURLToPath(new URL("./fixtures/gap_cases.json", import.meta.url)), "utf8"),
);
const CASES: GapRow[] = FIXTURE.rows;

test("summarize totals match the fixture", () => {
  const report = summarize(CASES);
  assert.equal(report.total, CASES.length);
  assert.equal(
    Object.values(report.counts).reduce((a, b) => a + b, 0),
    CASES.length,
  );
});

test("summarize accepts raw or diagnosed items", () => {
  assert.deepEqual(summarize(CASES).counts, summarize(classifyRows(CASES)).counts);
});

test("rollups partition the total", () => {
  const report = summarize(CASES);
  assert.equal(report.actionable + report.inconclusive + report.benign, report.total);
});

test("needs_review flags the 9 inconclusive cases", () => {
  const report = summarize(CASES);
  assert.equal(report.inconclusive, 9);
  assert.equal(report.needs_review.length, 9);
});

test("actionable counts the 2 real failures", () => {
  assert.equal(summarize(CASES).actionable, 2);
});
