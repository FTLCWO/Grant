import { useState } from "react";
import { activeCount, DEFAULT_FILTERS, type Filters, type SortKey } from "../lib/filter";

const SORTS: [SortKey, string][] = [
  ["overall", "Overall score"],
  ["upside", "Upside"],
  ["value", "Value"],
  ["quality", "Quality"],
  ["analyst", "Analyst"],
];
const INDEXES: [Filters["index"], string][] = [
  ["all", "All"],
  ["S&P 500", "S&P 500"],
  ["S&P 400", "MidCap 400"],
];

export function FilterBar({
  f,
  set,
  sectors,
  shown,
}: {
  f: Filters;
  set: (f: Filters) => void;
  sectors: string[];
  shown: number;
}) {
  const [open, setOpen] = useState(false);
  const n = activeCount(f);
  const upd = (p: Partial<Filters>) => set({ ...f, ...p });
  return (
    <div className="sticky top-0 z-30 -mx-4 border-b border-rule bg-paper/95 px-4 py-2 backdrop-blur">
      <div className="flex gap-2">
        <label className="relative flex-1">
          <span className="sr-only">Search by ticker or company</span>
          <input
            type="search"
            value={f.q}
            onChange={(e) => upd({ q: e.target.value })}
            placeholder="Search ticker or company"
            className="h-11 w-full rounded border border-rule bg-paper-2 px-3 text-base placeholder:text-ink-2"
          />
        </label>
        <button
          type="button"
          onClick={() => setOpen(!open)}
          aria-expanded={open}
          aria-controls="filter-panel"
          className="h-11 shrink-0 rounded border border-ink px-3 text-sm font-bold"
        >
          Filters{n ? ` (${n})` : ""}
        </button>
      </div>
      <div className="mt-1 flex items-center justify-between text-xs text-ink-2">
        <span aria-live="polite">{shown} shown</span>
        <label className="flex h-9 cursor-pointer items-center gap-2 font-semibold text-ink">
          <span>Top picks only</span>
          <input
            type="checkbox"
            role="switch"
            checked={f.topOnly}
            onChange={(e) => upd({ topOnly: e.target.checked })}
            className="peer sr-only"
          />
          <span
            aria-hidden
            className="relative h-6 w-10 rounded-full bg-rule transition peer-checked:bg-teal peer-focus-visible:outline-2 peer-focus-visible:outline-teal after:absolute after:top-0.5 after:left-0.5 after:size-5 after:rounded-full after:bg-paper-2 after:transition peer-checked:after:translate-x-4"
          />
        </label>
      </div>
      {open && (
        <div id="filter-panel" className="grid gap-3 pt-2 pb-2 sm:grid-cols-2">
          <fieldset>
            <legend className="mb-1 text-xs font-bold">Index</legend>
            <div className="flex overflow-hidden rounded border border-ink">
              {INDEXES.map(([v, label]) => (
                <button
                  key={v}
                  type="button"
                  aria-pressed={f.index === v}
                  onClick={() => upd({ index: v })}
                  className={`h-11 flex-1 text-sm font-semibold ${f.index === v ? "bg-ink text-paper" : ""}`}
                >
                  {label}
                </button>
              ))}
            </div>
          </fieldset>
          <label className="block">
            <span className="mb-1 block text-xs font-bold">Sector</span>
            <select
              value={f.sector}
              onChange={(e) => upd({ sector: e.target.value })}
              className="h-11 w-full rounded border border-rule bg-paper-2 px-2 text-base"
            >
              <option value="">All sectors</option>
              {sectors.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block text-xs font-bold">Sort by</span>
            <select
              value={f.sort}
              onChange={(e) => upd({ sort: e.target.value as SortKey })}
              className="h-11 w-full rounded border border-rule bg-paper-2 px-2 text-base"
            >
              {SORTS.map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 flex justify-between text-xs font-bold">
              <span>Minimum analysts</span>
              <span className="num">{f.minAnalysts}</span>
            </span>
            <input
              type="range"
              min={0}
              max={30}
              value={f.minAnalysts}
              onChange={(e) => upd({ minAnalysts: Number(e.target.value) })}
              className="h-11 w-full accent-teal"
            />
          </label>
          {n > 0 && (
            <button
              type="button"
              onClick={() => set({ ...DEFAULT_FILTERS, q: f.q })}
              className="h-11 justify-self-start text-sm font-semibold underline"
            >
              Reset filters
            </button>
          )}
        </div>
      )}
    </div>
  );
}
