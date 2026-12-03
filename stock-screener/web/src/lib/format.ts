const dash = "–";

export const usd = (x: number | null | undefined, digits = 2) =>
  x == null ? dash : `$${x.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;

export const pct = (x: number | null | undefined, digits = 0, signed = false) =>
  x == null ? dash : `${signed && x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x * 100).toFixed(digits)}%`;

export const mult = (x: number | null | undefined) => (x == null ? dash : `${x.toFixed(1)}×`);

export const fixed = (x: number | null | undefined, digits = 1) => (x == null ? dash : x.toFixed(digits));

export const bigUsd = (x: number | null | undefined) => {
  if (x == null) return dash;
  if (x >= 1e12) return `$${(x / 1e12).toFixed(2)}T`;
  if (x >= 1e9) return `$${(x / 1e9).toFixed(1)}B`;
  if (x >= 1e6) return `$${(x / 1e6).toFixed(0)}M`;
  return usd(x, 0);
};

/** Yahoo-style consensus label for a 1-5 mean rating. */
export function consensus(mean: number | null): string {
  if (mean == null) return dash;
  if (mean < 1.5) return "Strong Buy";
  if (mean < 2.5) return "Buy";
  if (mean < 3.5) return "Hold";
  if (mean < 4.5) return "Sell";
  return "Strong Sell";
}

export function asOf(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString("en-US", {
    weekday: "short", month: "short", day: "numeric", year: "numeric",
    hour: "numeric", minute: "2-digit", timeZone: "America/New_York", timeZoneName: "short",
  });
}

export const yahooAnalystUrl = (t: string) => `https://finance.yahoo.com/quote/${encodeURIComponent(t)}/analysis/`;
