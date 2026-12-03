import { useState } from "react";
import { href } from "../lib/router";
import { pct, usd } from "../lib/format";
import type { Stock } from "../types";
import { Upside } from "./ui";

const MAX_X = 2.2; // clamp the scale at 2.2x today's price

/** Low-to-high target range per stock, on a common "multiple of today's price" axis. */
export function TargetLadder({ stocks }: { stocks: Stock[] }) {
  const [active, setActive] = useState<string | null>(null);
  const rows = stocks.filter((s) => s.price && s.target_low && s.target_high && s.target_mean);
  if (!rows.length) return null;
  const lows = rows.map((s) => s.target_low! / s.price!);
  const minX = Math.max(0.3, Math.min(0.8, Math.floor(Math.min(...lows) * 10) / 10));
  const pos = (x: number) => ((Math.min(Math.max(x, minX), MAX_X) - minX) / (MAX_X - minX)) * 100;
  const ticks = [minX, 1, 1.5].filter((t, i, a) => t >= minX && a.indexOf(t) === i);

  return (
    <figure>
      <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2" aria-hidden>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-1.5 w-6 rounded-full bg-teal/35" /> Low–high target
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block size-2.5 rounded-full border-2 border-paper bg-teal ring-1 ring-teal" /> Mean target
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-3 w-0.5 bg-ink" /> Today's price
        </span>
      </div>
      <ol className="relative">
        {/* price line shared by every row */}
        <div
          aria-hidden
          className="pointer-events-none absolute top-0 bottom-6 w-0.5 bg-ink"
          style={{ left: `calc(3.5rem + (100% - 3.5rem - 3.25rem) * ${pos(1) / 100})` }}
        />
        {rows.map((s) => {
          const lo = s.target_low! / s.price!;
          const hi = s.target_high! / s.price!;
          const mean = s.target_mean! / s.price!;
          const clipped = hi > MAX_X;
          const open = active === s.ticker;
          const label = `${s.ticker}: targets ${usd(s.target_low)} to ${usd(s.target_high)}, mean ${usd(
            s.target_mean,
          )}, price ${usd(s.price)}, upside ${pct(s.upside, 0, true)}`;
          return (
            <li key={s.ticker} className="relative flex h-11 items-center">
              <a href={href.stock(s.ticker)} className="flex h-11 w-14 shrink-0 items-center text-sm font-bold hover:underline">
                {s.ticker}
              </a>
              <button
                type="button"
                aria-label={label}
                aria-expanded={open}
                onClick={() => setActive(open ? null : s.ticker)}
                onMouseEnter={() => setActive(s.ticker)}
                onMouseLeave={() => setActive((a) => (a === s.ticker ? null : a))}
                onBlur={() => setActive(null)}
                className="relative h-11 flex-1 cursor-pointer"
              >
                <span className="absolute inset-x-0 top-1/2 h-px bg-rule" aria-hidden />
                <span
                  aria-hidden
                  className={`absolute top-1/2 h-2 -translate-y-1/2 rounded-full ${open ? "bg-teal/55" : "bg-teal/35"}`}
                  style={{ left: `${pos(lo)}%`, width: `${Math.max(1, pos(hi) - pos(lo))}%` }}
                />
                {clipped && (
                  <span aria-hidden className="absolute top-1/2 right-0 -translate-y-1/2 text-[10px] text-teal-ink">
                    ▸
                  </span>
                )}
                <span
                  aria-hidden
                  className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-paper bg-teal"
                  style={{ left: `${pos(mean)}%` }}
                />
                {open && (
                  <span
                    role="tooltip"
                    className="absolute bottom-full left-1/2 z-20 w-56 -translate-x-1/2 rounded border border-rule bg-paper-2 p-2 text-left text-xs shadow-lg"
                  >
                    <strong className="block text-sm">{s.ticker} · {s.name}</strong>
                    <span className="num grid grid-cols-2 gap-x-2">
                      <span className="text-ink-2">Price</span> <span>{usd(s.price)}</span>
                      <span className="text-ink-2">Low</span> <span>{usd(s.target_low)}</span>
                      <span className="text-ink-2">Mean</span> <span>{usd(s.target_mean)}</span>
                      <span className="text-ink-2">High</span> <span>{usd(s.target_high)}{clipped ? " (off scale)" : ""}</span>
                    </span>
                  </span>
                )}
              </button>
              <Upside value={s.upside} className="w-13 shrink-0 text-right text-sm" />
            </li>
          );
        })}
        <li aria-hidden className="relative ml-14 mr-13 h-6 text-[10px] text-ink-2">
          {ticks.map((t) => (
            <span key={t} className="num absolute -translate-x-1/2 pt-1" style={{ left: `${pos(t)}%` }}>
              {t === 1 ? "Price" : `${t > 1 ? "+" : "−"}${Math.round(Math.abs(t - 1) * 100)}%`}
            </span>
          ))}
          <span className="num absolute right-0 translate-x-1/2 pt-1">+{Math.round((MAX_X - 1) * 100)}%</span>
        </li>
      </ol>
      <figcaption className="mt-1 text-xs text-ink-2">
        Analysts' 12-month price targets relative to today's price. The scale stops at {MAX_X}× price; ▸ marks a high
        target beyond it. Tap a row for figures.
      </figcaption>
    </figure>
  );
}
