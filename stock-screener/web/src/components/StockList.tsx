import { consensus, usd } from "../lib/format";
import { href } from "../lib/router";
import type { Stock } from "../types";
import { MiniBar, StarButton, Upside } from "./ui";

export function StockList({
  stocks,
  isStarred,
  toggleStar,
  limit,
}: {
  stocks: Stock[];
  isStarred: (t: string) => boolean;
  toggleStar: (t: string) => void;
  limit?: number;
}) {
  if (!stocks.length) return <p className="py-8 text-center text-ink-2">No stocks match these filters.</p>;
  const shown = limit ? stocks.slice(0, limit) : stocks;
  return (
    <ol className="divide-y divide-rule border-y border-rule">
      {shown.map((s) => (
        <li key={s.ticker} className="flex items-center">
          <a
            href={href.stock(s.ticker)}
            className="grid min-h-14 flex-1 grid-cols-[2rem_1fr_auto_2.5rem] items-center gap-x-2 py-2 pr-1 hover:bg-paper-2 sm:grid-cols-[2.5rem_minmax(0,1fr)_6rem_7rem_auto_4rem_3rem]"
          >
            <span className="num text-right text-sm text-ink-2" aria-label={s.rank ? `Rank ${s.rank}` : "Not ranked"}>
              {s.rank ?? "–"}
            </span>
            <span className="min-w-0">
              <span className="flex items-center gap-1.5">
                <strong className="text-base">{s.ticker}</strong>
                {s.top_pick && (
                  <span className="rounded-sm bg-teal px-1 text-[10px] font-bold text-paper uppercase" title="Top pick">
                    Pick
                  </span>
                )}
              </span>
              <span className="block truncate text-xs text-ink-2">{s.name}</span>
              <span className="num mt-0.5 block text-xs sm:hidden">
                {usd(s.price)} · {consensus(s.rating_mean)}
              </span>
              <span className="mt-1 flex gap-2 sm:hidden">
                <MiniBar label="Value" value={s.value_score} />
                <MiniBar label="Quality" value={s.quality_score} />
                <MiniBar label="Analyst" value={s.analyst_score} />
              </span>
            </span>
            <span className="num hidden text-right text-sm sm:block">{usd(s.price)}</span>
            <span className="hidden text-sm sm:block">
              {consensus(s.rating_mean)}
              <span className="num block text-xs text-ink-2">
                {s.rating_mean?.toFixed(2) ?? "–"} · {s.num_analysts ?? 0} analysts
              </span>
            </span>
            <span className="flex flex-col gap-0.5 max-sm:hidden">
              <MiniBar label="Value" value={s.value_score} />
              <MiniBar label="Quality" value={s.quality_score} />
              <MiniBar label="Analyst" value={s.analyst_score} />
            </span>
            <span className="text-right">
              <Upside value={s.upside} className="text-base" />
              <span className="block text-[10px] text-ink-2">upside</span>
            </span>
            <span className="text-right">
              <span className="num text-base font-extrabold">{s.composite.toFixed(0)}</span>
              <span className="block text-[10px] text-ink-2">score</span>
            </span>
          </a>
          <StarButton ticker={s.ticker} on={isStarred(s.ticker)} onToggle={() => toggleStar(s.ticker)} />
        </li>
      ))}
    </ol>
  );
}
