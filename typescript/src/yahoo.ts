/**
 * Yahoo Finance use-case: find and classify missing daily bars (network-optional).
 *
 * A missing-bar classifier is only interesting against a feed that has gaps —
 * and daily Yahoo data has plenty (weekends, exchange holidays). This turns a
 * series of present trading dates into gap diagnoses. `loadDates` reads them
 * offline from a Yahoo-schema CSV; `fetchDates` downloads live via the optional
 * `yahoo-finance2` dependency (dynamic import). The committed fixtures are
 * synthetic and merely mimic the Yahoo schema.
 */

import { readFileSync } from "node:fs";

import { diagnoseGap, evidenceRow, type GapDiagnosis } from "./classifier.ts";

const DATE = "Date";
const DAY_MS = 86_400_000;

/** Read the ISO (YYYY-MM-DD) dates from a Yahoo-schema CSV file path (offline). */
export function loadDates(csvPath: string, column: string = DATE): string[] {
  const text = readFileSync(csvPath, "utf8").trim();
  const lines = text.split(/\r?\n/);
  if (lines.length < 2) return [];
  const header = lines[0].split(",");
  const at = header.indexOf(column);
  if (at < 0) return [];
  return lines.slice(1).map((line) => line.split(",")[at]?.slice(0, 10));
}

/** Download live daily dates from Yahoo Finance via the optional `yahoo-finance2`. */
export async function fetchDates(
  symbol: string,
  options: { period1?: string; interval?: "1d" | "1wk" | "1mo" } = {},
): Promise<string[]> {
  const specifier = "yahoo-finance2";
  let yahooFinance: {
    historical: (
      symbol: string,
      query: { period1: string; interval: string },
    ) => Promise<Array<{ date: Date }>>;
  };
  try {
    const mod = (await import(specifier)) as { default: typeof yahooFinance };
    yahooFinance = mod.default;
  } catch {
    throw new Error(
      "fetchDates requires the optional 'yahoo-finance2' dependency. " +
        "Install it with: npm install yahoo-finance2",
    );
  }
  const result = await yahooFinance.historical(symbol, {
    period1: options.period1 ?? "2024-01-01",
    interval: options.interval ?? "1d",
  });
  return result.map((bar) => bar.date.toISOString().slice(0, 10));
}

/**
 * Return the weekday dates with no bar, between the first and last present date.
 * Weekends are never expected for a daily equities feed, so they are excluded.
 */
export function missingWeekdayDates(presentDates: readonly string[]): string[] {
  const present = [...new Set(presentDates.map((d) => d.slice(0, 10)))].sort();
  if (present.length < 2) return [];
  const presentSet = new Set(present);
  const end = Date.parse(present[present.length - 1]);
  const missing: string[] = [];
  for (let t = Date.parse(present[0]); t <= end; t += DAY_MS) {
    const iso = new Date(t).toISOString().slice(0, 10);
    const day = new Date(t).getUTCDay(); // 0=Sun … 6=Sat
    if (day >= 1 && day <= 5 && !presentSet.has(iso)) missing.push(iso);
  }
  return missing;
}

/**
 * Diagnose every missing weekday bar in a daily series. A holiday date classifies
 * as `closed_session`; any other missing weekday is `unknown` — the classifier
 * refuses to guess a halt or outage from date information alone.
 */
export function classifyDailyGaps(
  presentDates: readonly string[],
  options: { holidays?: readonly string[] } = {},
): Array<GapDiagnosis & { date: string }> {
  const holidays = new Set((options.holidays ?? []).map((h) => h.slice(0, 10)));
  return missingWeekdayDates(presentDates).map((iso) => {
    const isHoliday = holidays.has(iso);
    const row = evidenceRow({
      evidence_ids: isHoliday ? [`CAL-${iso}`, `HOLIDAY-${iso}`] : [`CAL-${iso}`],
      session_status: isHoliday ? "closed" : "open",
    });
    return { date: iso, ...diagnoseGap(row) };
  });
}

/** Convenience: load dates from a Yahoo CSV and classify its missing bars. */
export function classifyYahooGaps(
  csvPath: string,
  options: { holidays?: readonly string[]; column?: string } = {},
): Array<GapDiagnosis & { date: string }> {
  return classifyDailyGaps(loadDates(csvPath, options.column ?? DATE), {
    holidays: options.holidays,
  });
}
