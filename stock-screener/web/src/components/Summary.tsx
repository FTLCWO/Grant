import { useState } from "react";
import { asOf, pct } from "../lib/format";
import { href } from "../lib/router";
import type { Dataset } from "../types";

export function Summary({ data }: { data: Dataset }) {
  const s = data.summary;
  const figures = [
    { label: "Top picks", value: String(s.top_picks), sub: `of ${s.eligible} eligible` },
    { label: "Median upside", value: pct(s.median_upside, 0, true), sub: "of top picks", teal: true },
    {
      label: "Best overall",
      value: s.best_overall?.ticker ?? "–",
      sub: s.best_overall ? `score ${s.best_overall.composite.toFixed(0)}` : "",
      link: s.best_overall ? href.stock(s.best_overall.ticker) : undefined,
    },
    { label: "Most picks", value: s.top_sector?.name ?? "–", sub: s.top_sector ? `${s.top_sector.count} picks` : "", small: true },
  ];
  const [now] = useState(() => Date.now());
  const ageDays = (now - new Date(data.generated_at).getTime()) / 86_400_000;
  return (
    <header className="pt-4">
      {ageDays > 4 && !data.sample && (
        <p role="status" className="mb-3 border-l-4 border-claret bg-paper-2 p-3 text-sm">
          This data is {Math.floor(ageDays)} days old. The latest refresh may have failed, so figures may be out of date.
        </p>
      )}
      <p className="text-xs font-semibold tracking-wide text-ink-2 uppercase">
        <time dateTime={data.generated_at}>{asOf(data.generated_at)}</time> · {data.universe_size} stocks screened
      </p>
      <h1 className="mt-1 text-3xl leading-tight font-extrabold sm:text-4xl">{s.headline}</h1>
      <p className="mt-1 text-sm text-ink-2">
        Undervalued, fundamentally strong and backed by analysts: at least {pct(data.config.top_pick_min_upside)} upside
        to the mean target and a consensus of Buy or better.
      </p>
      <dl className="mt-4 grid grid-cols-2 border-t border-rule sm:grid-cols-4">
        {figures.map((f) => (
          <div key={f.label} className="border-b border-rule py-3 pr-2 odd:border-r sm:border-r sm:pl-3 sm:first:pl-0 sm:last:border-r-0 odd:pr-3 even:pl-3">
            <dt className="text-[11px] font-semibold tracking-wide text-ink-2 uppercase">{f.label}</dt>
            <dd className={`num flex min-h-11 items-center font-extrabold ${f.small ? "text-base leading-5" : "text-2xl"} ${f.teal ? "text-teal-ink" : ""}`}>
              {f.link ? (
                <a href={f.link} className="inline-flex min-h-11 items-center underline decoration-rule underline-offset-4 hover:decoration-ink">
                  {f.value}
                </a>
              ) : (
                f.value
              )}
            </dd>
            <dd className="text-xs text-ink-2">{f.sub}</dd>
          </div>
        ))}
      </dl>
      {data.market_note && (
        <aside className="mt-4 border-l-4 border-teal bg-paper-2 p-3 text-sm leading-relaxed" aria-label="Market note">
          <p className="mb-1 text-[11px] font-bold tracking-wide text-ink-2 uppercase">Today's note · written by AI from the data below</p>
          <p>{data.market_note.text}</p>
        </aside>
      )}
    </header>
  );
}
