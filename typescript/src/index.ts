/**
 * Fintech Missing-Bar Gap Classifier.
 *
 * Companion article (canonical): https://thefintechbuilder.com/market-data-engineering/data-quality/missing-bar-gap-classifier/
 * Catalog topic id: D01-F04-A01 (Domain D01 — Market Data Engineering / Family D01-F04 — Data Quality)
 */

export {
  GapClassifierError,
  CLASSES,
  evidenceRow,
  diagnoseGap,
  classifyGap,
  classifyRows,
  type GapClass,
  type GapRow,
  type GapDiagnosis,
  type BarState,
  type SessionStatus,
  type HaltStatus,
  type HeartbeatStatus,
  type SequenceStatus,
  type ActivityStatus,
} from "./classifier.ts";
export { ACTIONABLE, INCONCLUSIVE, BENIGN, summarize, type GapReport } from "./report.ts";
export {
  loadDates,
  fetchDates,
  missingWeekdayDates,
  classifyDailyGaps,
  classifyYahooGaps,
} from "./yahoo.ts";
