import type { ReactNode } from "react";
import type { Flag } from "../types";

export function MiniBar({ label, value }: { label: string; value: number }) {
  return (
    <span className="flex items-center gap-1" title={`${label} score ${value.toFixed(0)} of 100`}>
      <span className="w-3 text-[10px] font-semibold text-ink-2" aria-hidden>
        {label[0]}
      </span>
      <span
        className="relative h-1.5 w-6 overflow-hidden rounded-full bg-rule sm:w-12"
        role="meter"
        aria-label={`${label} score`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(value)}
      >
        <span className="absolute inset-y-0 left-0 rounded-full bg-ink" style={{ width: `${value}%` }} />
      </span>
    </span>
  );
}

export function StarButton({ on, onToggle, ticker }: { on: boolean; onToggle: () => void; ticker: string }) {
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-pressed={on}
      aria-label={on ? `Remove ${ticker} from watchlist` : `Add ${ticker} to watchlist`}
      className="grid size-11 shrink-0 place-items-center rounded-full text-xl hover:bg-paper-2"
    >
      <span aria-hidden className={on ? "text-claret" : "text-ink-2"}>
        {on ? "★" : "☆"}
      </span>
    </button>
  );
}

export function FlagChip({ flag }: { flag: Flag }) {
  const tone =
    flag.tone === "good"
      ? "border-teal text-teal-ink"
      : flag.tone === "risk"
        ? "border-claret text-claret"
        : "border-ink-2 text-ink-2";
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-semibold ${tone}`}>
      <span aria-hidden>{flag.tone === "risk" ? "!" : flag.tone === "good" ? "✓" : "i"}</span>
      {flag.label}
    </span>
  );
}

export function SectionTitle({ children, id }: { children: ReactNode; id?: string }) {
  return (
    <h2 id={id} className="rule-top mb-3 pt-2 text-sm font-extrabold tracking-wide uppercase">
      {children}
    </h2>
  );
}

export function Upside({ value, className = "" }: { value: number | null; className?: string }) {
  if (value == null) return <span className={`text-ink-2 ${className}`}>–</span>;
  const cls = value >= 0 ? "text-teal-ink" : "text-claret";
  return (
    <span className={`num font-bold ${cls} ${className}`}>
      {value >= 0 ? "+" : "−"}
      {Math.abs(value * 100).toFixed(0)}%
    </span>
  );
}

export function Skeleton() {
  return (
    <div aria-busy="true" aria-label="Loading today's screen" className="mx-auto max-w-5xl px-4 py-6">
      <div className="skeleton mb-3 h-4 w-48" />
      <div className="skeleton mb-6 h-9 w-full max-w-md" />
      <div className="mb-8 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="skeleton h-16" />
        ))}
      </div>
      <div className="skeleton mb-8 h-56" />
      {Array.from({ length: 8 }, (_, i) => (
        <div key={i} className="skeleton mb-2 h-14" />
      ))}
    </div>
  );
}
