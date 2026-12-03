import type { Stock } from "../types";

export type SortKey = "overall" | "upside" | "value" | "quality" | "analyst";
export interface Filters {
  q: string;
  index: "all" | "S&P 500" | "S&P 400";
  sector: string;
  sort: SortKey;
  topOnly: boolean;
  minAnalysts: number;
}
export const DEFAULT_FILTERS: Filters = { q: "", index: "all", sector: "", sort: "overall", topOnly: false, minAnalysts: 5 };

const sortVal: Record<SortKey, (s: Stock) => number> = {
  overall: (s) => s.composite,
  upside: (s) => s.upside ?? -Infinity,
  value: (s) => s.value_score,
  quality: (s) => s.quality_score,
  analyst: (s) => s.analyst_score,
};

export function applyFilters(stocks: Stock[], f: Filters): Stock[] {
  const q = f.q.trim().toLowerCase();
  const out = stocks.filter(
    (s) =>
      (!q || s.ticker.toLowerCase().includes(q) || s.name.toLowerCase().includes(q)) &&
      (f.index === "all" || s.index === f.index) &&
      (!f.sector || s.sector === f.sector) &&
      (!f.topOnly || s.top_pick) &&
      (s.num_analysts ?? 0) >= f.minAnalysts,
  );
  const key = sortVal[f.sort];
  // Eligible stocks always come before ineligible ones, so ranks stay meaningful.
  return out.sort((a, b) => Number(b.eligible) - Number(a.eligible) || key(b) - key(a));
}

export function activeCount(f: Filters): number {
  return (
    Number(f.index !== "all") +
    Number(!!f.sector) +
    Number(f.sort !== "overall") +
    Number(f.topOnly) +
    Number(f.minAnalysts !== DEFAULT_FILTERS.minAnalysts)
  );
}
