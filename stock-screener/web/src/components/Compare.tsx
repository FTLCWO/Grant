import { useState } from "react";
import { consensus, fixed, mult, pct, usd } from "../lib/format";
import { href } from "../lib/router";
import type { Stock } from "../types";
import { Upside } from "./ui";

type Metric = { label: string; get: (s: Stock) => number | null; fmt: (v: number | null) => string; better?: "high" | "low" };

const METRICS: Metric[] = [
  { label: "Score", get: (s) => s.composite, fmt: (v) => fixed(v, 0), better: "high" },
  { label: "Value", get: (s) => s.value_score, fmt: (v) => fixed(v, 0), better: "high" },
  { label: "Quality", get: (s) => s.quality_score, fmt: (v) => fixed(v, 0), better: "high" },
  { label: "Analyst", get: (s) => s.analyst_score, fmt: (v) => fixed(v, 0), better: "high" },
  { label: "Price", get: (s) => s.price, fmt: (v) => usd(v) },
  { label: "Mean target", get: (s) => s.target_mean, fmt: (v) => usd(v) },
  { label: "Upside", get: (s) => s.upside, fmt: (v) => pct(v, 0, true), better: "high" },
  { label: "Mean rating", get: (s) => s.rating_mean, fmt: (v) => fixed(v, 2), better: "low" },
  { label: "Analysts", get: (s) => s.num_analysts, fmt: (v) => fixed(v, 0) },
  { label: "Forward P/E", get: (s) => (s.forward_pe != null && s.forward_pe > 0 ? s.forward_pe : null), fmt: mult, better: "low" },
  { label: "EV / EBITDA", get: (s) => (s.ev_ebitda != null && s.ev_ebitda > 0 ? s.ev_ebitda : null), fmt: mult, better: "low" },
  { label: "FCF yield", get: (s) => s.fcf_yield, fmt: (v) => pct(v, 1), better: "high" },
  { label: "PEG", get: (s) => (s.peg != null && s.peg > 0 ? s.peg : null), fmt: (v) => fixed(v, 2), better: "low" },
  { label: "P / S", get: (s) => s.ps, fmt: mult, better: "low" },
  { label: "ROE", get: (s) => s.roe, fmt: (v) => pct(v, 1), better: "high" },
  { label: "Operating margin", get: (s) => s.operating_margin, fmt: (v) => pct(v, 1), better: "high" },
  { label: "Debt / equity", get: (s) => s.debt_to_equity, fmt: mult, better: "low" },
  { label: "Revenue growth", get: (s) => s.revenue_growth, fmt: (v) => pct(v, 1, true), better: "high" },
  { label: "EPS growth", get: (s) => s.eps_growth, fmt: (v) => pct(v, 1, true), better: "high" },
];

export function Compare({
  all,
  tickers,
  setTickers,
}: {
  all: Stock[];
  tickers: string[];
  setTickers: (t: string[]) => void;
}) {
  const [q, setQ] = useState("");
  const bySym = new Map(all.map((s) => [s.ticker, s]));
  const picked = tickers.map((t) => bySym.get(t)).filter((s): s is Stock => !!s);
  const matches =
    q.trim().length > 0
      ? all
          .filter((s) => !tickers.includes(s.ticker) && (s.ticker.includes(q.toUpperCase()) || s.name.toLowerCase().includes(q.toLowerCase())))
          .slice(0, 6)
      : [];
  return (
    <section className="pt-4">
      <h1 className="mb-1 text-3xl font-extrabold">Compare</h1>
      <p className="mb-4 text-sm text-ink-2">Up to three stocks side by side. The best figure in each row is marked ●.</p>
      {picked.length < 3 && (
        <div className="relative mb-4">
          <label>
            <span className="sr-only">Add a stock to compare</span>
            <input
              type="search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Add a ticker or company"
              className="h-11 w-full rounded border border-rule bg-paper-2 px-3 text-base placeholder:text-ink-2"
            />
          </label>
          {matches.length > 0 && (
            <ul className="absolute inset-x-0 top-full z-20 rounded-b border border-rule bg-paper-2 shadow-lg">
              {matches.map((s) => (
                <li key={s.ticker}>
                  <button
                    type="button"
                    className="flex h-11 w-full items-center gap-2 px-3 text-left hover:bg-paper"
                    onClick={() => {
                      setTickers([...tickers, s.ticker]);
                      setQ("");
                    }}
                  >
                    <strong>{s.ticker}</strong> <span className="truncate text-sm text-ink-2">{s.name}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {picked.length === 0 ? (
        <p className="py-8 text-center text-ink-2">Search above, or use "Add to compare" on a stock's page.</p>
      ) : (
        <table className="w-full table-fixed text-sm">
          <caption className="sr-only">Side-by-side comparison</caption>
          <thead>
            <tr className="border-b border-ink">
              <th scope="col" className="w-[34%] pb-2 text-left align-bottom text-[11px] font-semibold tracking-wide text-ink-2 uppercase">
                Metric
              </th>
              {picked.map((s) => (
                <th key={s.ticker} scope="col" className="pb-2 text-right align-bottom">
                  <a href={href.stock(s.ticker)} className="flex min-h-11 items-center justify-end text-base font-extrabold underline decoration-rule underline-offset-4">
                    {s.ticker}
                  </a>
                  <span className="block truncate text-[11px] font-normal text-ink-2">{consensus(s.rating_mean)}</span>
                  <button
                    type="button"
                    onClick={() => setTickers(tickers.filter((t) => t !== s.ticker))}
                    className="h-11 min-w-11 text-xs font-semibold text-claret underline"
                    aria-label={`Remove ${s.ticker} from compare`}
                  >
                    Remove
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {METRICS.map((m) => {
              const vals = picked.map((s) => m.get(s));
              const nums = vals.filter((v): v is number => v != null);
              const best = m.better && nums.length > 1 ? (m.better === "high" ? Math.max(...nums) : Math.min(...nums)) : null;
              return (
                <tr key={m.label} className="border-b border-rule">
                  <th scope="row" className="py-2 text-left font-normal">{m.label}</th>
                  {vals.map((v, i) => (
                    <td key={picked[i].ticker} className="num py-2 text-right">
                      {m.label === "Upside" ? <Upside value={v} /> : <span className={v === best ? "font-bold" : ""}>{m.fmt(v)}</span>}
                      {v != null && v === best && <span className="ml-1 text-teal" aria-label="best">●</span>}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
