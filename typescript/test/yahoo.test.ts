import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { test } from "node:test";

import { summarize } from "../src/report.ts";
import { classifyDailyGaps, classifyYahooGaps, loadDates, missingWeekdayDates } from "../src/yahoo.ts";

const FIXTURE = fileURLToPath(new URL("./fixtures/synthetic_yahoo_ohlcv.csv", import.meta.url));
const HOLIDAY = "2026-01-19"; // a Monday with no bar in the fixture

test("loadDates reads the Date column", () => {
  const dates = loadDates(FIXTURE);
  assert.equal(dates.length, 20);
  assert.equal(dates[0], "2026-01-05");
  assert.ok(!dates.includes(HOLIDAY));
});

test("finds the single missing weekday", () => {
  assert.deepEqual(missingWeekdayDates(loadDates(FIXTURE)), [HOLIDAY]);
});

test("weekends are not gaps", () => {
  assert.deepEqual(missingWeekdayDates(["2026-01-16", "2026-01-20", "2026-01-21"]), [HOLIDAY]);
  assert.deepEqual(missingWeekdayDates(["2026-01-16", "2026-01-19", "2026-01-20"]), []);
});

test("unexplained gap is unknown", () => {
  const result = classifyYahooGaps(FIXTURE);
  assert.equal(result.length, 1);
  assert.equal(result[0].date, HOLIDAY);
  assert.equal(result[0].classification, "unknown");
});

test("holiday gap is closed_session", () => {
  const result = classifyYahooGaps(FIXTURE, { holidays: [HOLIDAY] });
  assert.equal(result[0].classification, "closed_session");
  assert.equal(result[0].decisive_layer, "session");
});

test("summary over daily gaps", () => {
  const report = summarize(classifyDailyGaps(loadDates(FIXTURE), { holidays: [HOLIDAY] }));
  assert.equal(report.total, 1);
  assert.equal(report.benign, 1);
  assert.equal(report.inconclusive, 0);
});
