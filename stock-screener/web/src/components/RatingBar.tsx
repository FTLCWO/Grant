import type { Stock } from "../types";

const LEVELS = [
  { key: "strong_buy", label: "Strong Buy", cls: "bg-r1" },
  { key: "buy", label: "Buy", cls: "bg-r2" },
  { key: "hold", label: "Hold", cls: "bg-r3" },
  { key: "sell", label: "Sell", cls: "bg-r4" },
  { key: "strong_sell", label: "Strong Sell", cls: "bg-r5" },
] as const;

export function RatingBar({ s }: { s: Stock }) {
  const counts = LEVELS.map((l) => s[l.key] ?? 0);
  const total = counts.reduce((a, b) => a + b, 0);
  if (!total) return <p className="text-sm text-ink-2">No rating breakdown available.</p>;
  return (
    <div>
      <div
        className="flex h-4 gap-0.5"
        role="img"
        aria-label={LEVELS.map((l, i) => `${l.label} ${counts[i]}`).join(", ")}
      >
        {LEVELS.map((l, i) =>
          counts[i] ? (
            <span
              key={l.key}
              className={`${l.cls} first:rounded-l last:rounded-r`}
              style={{ flexGrow: counts[i] }}
              title={`${l.label}: ${counts[i]}`}
            />
          ) : null,
        )}
      </div>
      <ul className="mt-2 grid grid-cols-3 gap-x-3 gap-y-1 text-xs sm:grid-cols-5" aria-hidden>
        {LEVELS.map((l, i) => (
          <li key={l.key} className="flex items-center gap-1.5">
            <span className={`size-2.5 rounded-sm ${l.cls}`} />
            <span className="text-ink-2">{l.label}</span>
            <strong className="num">{counts[i]}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
