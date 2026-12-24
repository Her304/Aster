import { execute, queryAll } from "@/lib/db";
import { FUNNEL_ORDER, type FunnelEvent } from "@/lib/funnel-events";

function day(at = new Date()) {
  return at.toISOString().slice(0, 10);
}

/** Adds one to today's count for a funnel step. Never throws: counting must not break the request. */
export async function recordEvent(event: FunnelEvent) {
  try {
    await execute(
      `INSERT INTO funnel_counts (day, event, count) VALUES (?, ?, 1)
       ON CONFLICT(day, event) DO UPDATE SET count = funnel_counts.count + 1`,
      [day(), event],
    );
  } catch (caught) {
    console.error("[aster] funnel count failed", caught);
  }
}

export interface FunnelSummary {
  days: number;
  totals: Array<{ event: FunnelEvent; count: number; last7: number }>;
}

/** Totals for each step over the last `days` days, and over the last seven. */
export async function funnelSummary(days = 28): Promise<FunnelSummary> {
  const since = day(new Date(Date.now() - (days - 1) * 86_400_000));
  const week = day(new Date(Date.now() - 6 * 86_400_000));
  const rows = await queryAll<{ day: string; event: string; count: number | string }>(
    "SELECT day, event, count FROM funnel_counts WHERE day >= ?",
    [since],
  );
  return {
    days,
    totals: FUNNEL_ORDER.map((event) => {
      const matching = rows.filter((row) => row.event === event);
      return {
        event,
        count: matching.reduce((sum, row) => sum + Number(row.count), 0),
        last7: matching.filter((row) => row.day >= week).reduce((sum, row) => sum + Number(row.count), 0),
      };
    }),
  };
}
