/**
 * Aggregate many gap diagnoses into a data-quality report.
 *
 * Classifying one slot answers "why is this bar missing?". Operating a feed needs
 * the rollup: how many gaps are benign, how many are real failures, and which
 * still need a human. `summarize` answers that in one pass, and is explicit about
 * which classes are actionable vs inconclusive.
 */

import { CLASSES, diagnoseGap, type GapClass, type GapRow } from "./classifier.ts";

/** Real problems an operator should page on / open a ticket for. */
export const ACTIONABLE: ReadonlySet<GapClass> = new Set(["feed_outage", "bar_builder_error"]);
/** Not a confident answer — needs more evidence or a human. */
export const INCONCLUSIVE: ReadonlySet<GapClass> = new Set(["unknown", "conflicting_evidence"]);
/** Expected, explainable absences. */
export const BENIGN: ReadonlySet<GapClass> = new Set([
  "present",
  "closed_session",
  "expected_halt",
  "inactive",
]);

export interface GapReport {
  total: number;
  counts: Record<GapClass, number>;
  actionable: number;
  inconclusive: number;
  benign: number;
  needs_review: number[];
}

type Item = GapRow | { classification: GapClass };

function classificationOf(item: Item): GapClass {
  if ("classification" in item && item.classification) return item.classification as GapClass;
  return diagnoseGap(item as GapRow).classification;
}

/** Return counts per class plus actionable / inconclusive / benign rollups. */
export function summarize(items: Iterable<Item>): GapReport {
  const counts = Object.fromEntries([...CLASSES].map((name) => [name, 0])) as Record<GapClass, number>;
  const needsReview: number[] = [];
  let total = 0;
  let index = 0;
  for (const item of items) {
    const classification = classificationOf(item);
    counts[classification] = (counts[classification] ?? 0) + 1;
    total += 1;
    if (INCONCLUSIVE.has(classification)) needsReview.push(index);
    index += 1;
  }
  const sum = (set: ReadonlySet<GapClass>) =>
    [...set].reduce((acc, name) => acc + counts[name], 0);
  return {
    total,
    counts,
    actionable: sum(ACTIONABLE),
    inconclusive: sum(INCONCLUSIVE),
    benign: sum(BENIGN),
    needs_review: needsReview,
  };
}
