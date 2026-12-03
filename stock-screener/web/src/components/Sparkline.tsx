import { useRef, useState } from "react";

interface Series {
  label: string;
  values: (number | null)[];
  dashed?: boolean;
}

const W = 300;
const H = 64;

/** Small line chart with a hover/drag crosshair. One y-scale shared by its series. */
export function Sparkline({
  title,
  dates,
  series,
  format,
}: {
  title: string;
  dates: string[];
  series: Series[];
  format: (v: number | null) => string;
}) {
  const [idx, setIdx] = useState<number | null>(null);
  const ref = useRef<SVGSVGElement>(null);
  const all = series.flatMap((s) => s.values).filter((v): v is number => v != null);
  if (dates.length < 2 || !all.length) {
    return (
      <div>
        <h3 className="text-xs font-bold">{title}</h3>
        <p className="text-xs text-ink-2">Not enough history yet: it builds up one point per trading day.</p>
      </div>
    );
  }
  let lo = Math.min(...all);
  let hi = Math.max(...all);
  if (hi - lo < 1e-9) {
    lo -= 1;
    hi += 1;
  }
  const pad = (hi - lo) * 0.1;
  lo -= pad;
  hi += pad;
  const x = (i: number) => (i / (dates.length - 1)) * W;
  const y = (v: number) => H - ((v - lo) / (hi - lo)) * H;
  const path = (vals: (number | null)[]) =>
    vals
      .map((v, i) => (v == null ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`))
      .reduce<string>((d, p, i, arr) => (p == null ? d : d + (i === 0 || arr[i - 1] == null ? "M" : "L") + p), "");

  const onMove = (e: React.PointerEvent) => {
    const r = ref.current!.getBoundingClientRect();
    const f = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
    setIdx(Math.round(f * (dates.length - 1)));
  };
  const last = dates.length - 1;
  const shown = idx ?? last;

  return (
    <figure>
      <figcaption className="mb-1 flex items-baseline justify-between gap-2 text-xs">
        <span className="font-bold">{title}</span>
        <span className="num text-ink-2">
          {dates[shown]}:{" "}
          {series.map((s, i) => (
            <span key={s.label}>
              {i > 0 && " · "}
              {series.length > 1 && `${s.label} `}
              <strong className="text-ink">{format(s.values[shown])}</strong>
            </span>
          ))}
        </span>
      </figcaption>
      <svg
        ref={ref}
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="none"
        className="h-16 w-full touch-none overflow-visible"
        role="img"
        aria-label={`${title}, ${dates[0]} to ${dates[last]}: ${series
          .map((s) => `${s.label} from ${format(s.values[0])} to ${format(s.values[last])}`)
          .join("; ")}`}
        onPointerMove={onMove}
        onPointerDown={onMove}
        onPointerLeave={() => setIdx(null)}
      >
        <line x1={0} x2={W} y1={H} y2={H} className="stroke-rule" strokeWidth={1} vectorEffect="non-scaling-stroke" />
        {series.map((s, i) => (
          <path
            key={s.label}
            d={path(s.values)}
            fill="none"
            className={i === 0 ? "stroke-ink" : "stroke-teal"}
            strokeWidth={2}
            strokeDasharray={s.dashed ? "4 3" : undefined}
            strokeLinejoin="round"
            strokeLinecap="round"
            vectorEffect="non-scaling-stroke"
          />
        ))}
        {idx != null && (
          <line x1={x(idx)} x2={x(idx)} y1={0} y2={H} className="stroke-ink-2" strokeWidth={1} vectorEffect="non-scaling-stroke" />
        )}
      </svg>
      {series.length > 1 && (
        <div className="mt-1 flex gap-3 text-[11px] text-ink-2" aria-hidden>
          {series.map((s, i) => (
            <span key={s.label} className="flex items-center gap-1">
              <svg width="16" height="4">
                <line x1="0" x2="16" y1="2" y2="2" className={i === 0 ? "stroke-ink" : "stroke-teal"} strokeWidth="2"
                  strokeDasharray={s.dashed ? "4 3" : undefined} />
              </svg>
              {s.label}
            </span>
          ))}
        </div>
      )}
    </figure>
  );
}
