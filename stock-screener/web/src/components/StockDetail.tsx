import type { ReactNode } from "react";
import { bigUsd, consensus, fixed, mult, pct, usd, yahooAnalystUrl } from "../lib/format";
import { href } from "../lib/router";
import type { History, Stock } from "../types";
import { RatingBar } from "./RatingBar";
import { Sparkline } from "./Sparkline";
import { FlagChip, SectionTitle, StarButton, Upside } from "./ui";

type Row = { label: string; value: string; pctKey?: string; hint?: string };

function Table({ rows, s, caption }: { rows: Row[]; s: Stock; caption: string }) {
  const peers = s.peer_group === "All stocks" ? "all stocks" : `${s.peer_group} peers`;
  return (
    <table className="w-full text-sm">
      <caption className="sr-only">{caption}</caption>
      <thead>
        <tr className="border-b border-ink text-left text-[11px] tracking-wide text-ink-2 uppercase">
          <th scope="col" className="py-1 font-semibold">Metric</th>
          <th scope="col" className="py-1 text-right font-semibold">Value</th>
          <th scope="col" className="py-1 pl-3 text-right font-semibold">
            <abbr title={`Percentile vs ${peers}: 100 = best`} className="no-underline">vs peers</abbr>
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => {
          const p = r.pctKey ? s.percentiles[r.pctKey] : undefined;
          return (
            <tr key={r.label} className="border-b border-rule">
              <th scope="row" className="py-2 text-left font-normal">
                {r.label}
                {r.hint && <span className="block text-[11px] text-ink-2">{r.hint}</span>}
              </th>
              <td className="num py-2 text-right font-semibold">{r.value}</td>
              <td className="num py-2 pl-3 text-right">
                {p == null ? (
                  <span className="text-ink-2">–</span>
                ) : (
                  <span className="inline-flex items-center gap-1.5">
                    <span className="relative h-1.5 w-10 overflow-hidden rounded-full bg-rule" aria-hidden>
                      <span className="absolute inset-y-0 left-0 rounded-full bg-ink" style={{ width: `${p}%` }} />
                    </span>
                    <span className="w-7">{p}</span>
                  </span>
                )}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`mb-8 ${className}`}>{children}</section>;
}

export function StockDetail({
  s,
  history,
  starred,
  toggleStar,
  inCompare,
  toggleCompare,
  compareCount,
}: {
  s: Stock;
  history: History | null;
  starred: boolean;
  toggleStar: () => void;
  inCompare: boolean;
  toggleCompare: () => void;
  compareCount: number;
}) {
  const change = (t: number | null) => (t != null && s.price ? t / s.price - 1 : null);
  const targets = [
    { label: "Bear", sub: "lowest target", v: s.target_low },
    { label: "Base", sub: "mean target", v: s.target_mean },
    { label: "Bull", sub: "highest target", v: s.target_high },
  ];
  const windows = [
    { days: 30, v: s.target_avg_30d, n: s.target_n_30d },
    { days: 90, v: s.target_avg_90d, n: s.target_n_90d },
    { days: 365, v: s.target_avg_365d, n: s.target_n_365d },
  ];
  const pts = history?.series[s.ticker] ?? [];
  const trend = s.note.trend;

  return (
    <article className="pt-3">
      <a href={href.home} className="inline-flex h-11 items-center text-sm font-semibold underline">
        ← All stocks
      </a>
      <header className="mb-6 flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <p className="text-xs font-semibold tracking-wide text-ink-2 uppercase">
            {s.sector} · {s.index === "S&P 400" ? "MidCap 400" : s.index}
          </p>
          <h1 className="text-3xl font-extrabold">
            {s.ticker} <span className="text-lg font-semibold text-ink-2">{s.name}</span>
          </h1>
          <p className="text-xs text-ink-2">{s.sub_industry}</p>
        </div>
        <StarButton ticker={s.ticker} on={starred} onToggle={toggleStar} />
      </header>

      <dl className="mb-6 grid grid-cols-2 gap-px overflow-hidden rounded border border-rule bg-rule sm:grid-cols-4">
        {[
          ["Price", <span className="num">{usd(s.price)}</span>],
          ["Upside to mean", <Upside value={s.upside} />],
          ["Consensus", <>{consensus(s.rating_mean)} <span className="num text-sm text-ink-2">{fixed(s.rating_mean, 2)}</span></>],
          ["Score", <><span className="num">{s.composite.toFixed(0)}</span> <span className="text-sm text-ink-2">{s.rank ? `rank ${s.rank}` : "not ranked"}</span></>],
        ].map(([k, v], i) => (
          <div key={i} className="bg-paper-2 p-3">
            <dt className="text-[11px] font-semibold tracking-wide text-ink-2 uppercase">{k}</dt>
            <dd className="text-xl font-extrabold">{v}</dd>
          </div>
        ))}
      </dl>

      {!s.eligible && (
        <p className="mb-6 border-l-4 border-claret bg-paper-2 p-3 text-sm">
          Not ranked: fewer than 5 analysts cover this stock, or it has no mean target.
        </p>
      )}

      <div className="mb-6 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={toggleCompare}
          aria-pressed={inCompare}
          className="h-11 rounded border border-ink px-4 text-sm font-bold"
        >
          {inCompare ? "✓ In compare" : compareCount >= 3 ? "Compare (replaces oldest)" : "Add to compare"}
        </button>
        <a
          href={yahooAnalystUrl(s.ticker)}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex h-11 items-center rounded border border-rule px-4 text-sm font-semibold"
        >
          Yahoo Finance analysis ↗
        </a>
      </div>

      <div className="grid gap-x-10 md:grid-cols-2">
        <Card>
          <SectionTitle>12-month targets</SectionTitle>
          <ul className="grid grid-cols-3 gap-2">
            {targets.map((t) => (
              <li key={t.label} className="rounded border border-rule bg-paper-2 p-2 text-center">
                <span className="block text-xs font-bold">{t.label}</span>
                <span className="num block text-lg font-extrabold">{usd(t.v)}</span>
                <Upside value={change(t.v)} className="text-sm" />
                <span className="block text-[10px] text-ink-2">{t.sub}</span>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-ink-2">
            Median target {usd(s.target_median)} · {s.num_analysts ?? 0} analysts
          </p>
        </Card>

        <Card>
          <SectionTitle>Target trend</SectionTitle>
          <table className="w-full text-sm">
            <caption className="sr-only">Average price target published in each window</caption>
            <thead>
              <tr className="border-b border-ink text-left text-[11px] tracking-wide text-ink-2 uppercase">
                <th scope="col" className="py-1 font-semibold">Published in last</th>
                <th scope="col" className="py-1 text-right font-semibold">Avg target</th>
                <th scope="col" className="py-1 text-right font-semibold">vs price</th>
                <th scope="col" className="py-1 text-right font-semibold">Firms</th>
              </tr>
            </thead>
            <tbody>
              {windows.map((w) => (
                <tr key={w.days} className="border-b border-rule">
                  <th scope="row" className="py-2 text-left font-normal">{w.days} days</th>
                  <td className="num py-2 text-right font-semibold">{usd(w.v)}</td>
                  <td className="py-2 text-right"><Upside value={change(w.v)} className="text-sm" /></td>
                  <td className="num py-2 text-right">{w.n ?? 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-sm">
            {trend ? (
              <span className={trend.direction === "raised" ? "font-semibold text-teal-ink" : trend.direction === "cut" ? "font-semibold text-claret" : ""}>
                <span aria-hidden>{trend.direction === "raised" ? "▲" : trend.direction === "cut" ? "▼" : "▶"}</span>{" "}
              </span>
            ) : null}
            {s.note.targets ?? "Not enough dated targets to show a trend."}
          </p>
          {(s.targets_raised_90d ?? 0) + (s.targets_lowered_90d ?? 0) > 0 && (
            <p className="mt-1 text-xs text-ink-2">
              Last 90 days: {s.targets_raised_90d} raised, {s.targets_lowered_90d} lowered.
            </p>
          )}
        </Card>

        <Card>
          <SectionTitle>Analyst ratings</SectionTitle>
          <RatingBar s={s} />
        </Card>

        <Card>
          <SectionTitle>Flags and note</SectionTitle>
          {s.flags.length > 0 && (
            <ul className="mb-3 flex flex-wrap gap-1.5">
              {s.flags.map((f) => (
                <li key={f.id}><FlagChip flag={f} /></li>
              ))}
            </ul>
          )}
          {s.note.positives.length > 0 && (
            <>
              <h3 className="text-xs font-bold text-teal-ink uppercase">Positives</h3>
              <ul className="mb-2 list-disc pl-5 text-sm">
                {s.note.positives.map((p) => <li key={p}>{p}</li>)}
              </ul>
            </>
          )}
          {s.note.watch.length > 0 && (
            <>
              <h3 className="text-xs font-bold text-claret uppercase">Watch</h3>
              <ul className="mb-2 list-disc pl-5 text-sm">
                {s.note.watch.map((p) => <li key={p}>{p}</li>)}
              </ul>
            </>
          )}
          {!s.note.positives.length && !s.note.watch.length && (
            <p className="text-sm text-ink-2">Nothing stands out in either direction.</p>
          )}
        </Card>

        <Card>
          <SectionTitle>Valuation · score {s.value_score.toFixed(0)}</SectionTitle>
          <Table
            s={s}
            caption="Valuation"
            rows={[
              { label: "Forward P/E", value: s.forward_pe != null && s.forward_pe <= 0 ? "Loss" : mult(s.forward_pe), pctKey: "forward_pe" },
              { label: "Trailing P/E", value: mult(s.trailing_pe) },
              { label: "EV / EBITDA", value: s.ev_ebitda != null && s.ev_ebitda <= 0 ? "Neg." : mult(s.ev_ebitda), pctKey: "ev_ebitda" },
              { label: "FCF yield", value: pct(s.fcf_yield, 1), pctKey: "fcf_yield" },
              { label: "PEG", value: s.peg != null && s.peg <= 0 ? "Neg." : fixed(s.peg, 2), pctKey: "peg" },
              { label: "Price / sales", value: mult(s.ps), pctKey: "ps" },
              { label: "Price / book", value: mult(s.pb) },
              { label: "Market cap", value: bigUsd(s.market_cap) },
            ]}
          />
        </Card>

        <Card>
          <SectionTitle>Fundamentals · score {s.quality_score.toFixed(0)}</SectionTitle>
          <Table
            s={s}
            caption="Fundamentals"
            rows={[
              { label: "Return on equity", value: pct(s.roe, 1), pctKey: "roe" },
              { label: "ROIC", value: pct(s.roic, 1) },
              { label: "Gross margin", value: pct(s.gross_margin, 1) },
              { label: "Operating margin", value: pct(s.operating_margin, 1), pctKey: "operating_margin" },
              { label: "Net margin", value: pct(s.net_margin, 1) },
              { label: "Debt / equity", value: mult(s.debt_to_equity), pctKey: "debt_to_equity" },
              { label: "Current ratio", value: fixed(s.current_ratio, 2), pctKey: "current_ratio" },
              { label: "Revenue growth y/y", value: pct(s.revenue_growth, 1, true), pctKey: "revenue_growth" },
              { label: "EPS growth y/y", value: pct(s.eps_growth, 1, true), pctKey: "eps_growth" },
              { label: "Next-FY EPS estimate", value: usd(s.next_fy_eps), hint: `growth ${pct(s.next_fy_eps_growth, 1, true)}`, pctKey: "next_fy_eps_growth" },
            ]}
          />
        </Card>

        <Card className="md:col-span-2">
          <SectionTitle>Last {history?.days ?? 90} days</SectionTitle>
          {!history ? (
            <div className="skeleton h-24" aria-label="Loading history" />
          ) : (
            <div className="grid gap-6 sm:grid-cols-2">
              <Sparkline
                title="Composite score"
                dates={pts.map((p) => p[0])}
                series={[{ label: "Score", values: pts.map((p) => p[1]) }]}
                format={(v) => (v == null ? "–" : v.toFixed(1))}
              />
              <Sparkline
                title="Price and mean target"
                dates={pts.map((p) => p[0])}
                series={[
                  { label: "Price", values: pts.map((p) => p[2]) },
                  { label: "Mean target", values: pts.map((p) => p[3]), dashed: true },
                ]}
                format={(v) => usd(v)}
              />
            </div>
          )}
        </Card>
      </div>
      <p className="mb-6 text-xs text-ink-2">
        Peer group: {s.peer_group === "All stocks" ? `all ${s.peer_count} stocks (sector too small to rank alone)` : `${s.peer_count} ${s.peer_group} stocks`}.
        Percentiles: 100 is the best in the group.
      </p>
    </article>
  );
}
