export type Tone = "good" | "risk" | "info";
export interface Flag { id: string; label: string; tone: Tone }
export interface Trend { direction: "raised" | "cut" | "flat"; change: number; window: number }
export interface Note { positives: string[]; watch: string[]; targets: string | null; trend: Trend | null; text: string }

export interface Stock {
  ticker: string; name: string; sector: string; sub_industry: string; index: string;
  price: number | null; market_cap: number | null;
  forward_pe: number | null; trailing_pe: number | null; ev_ebitda: number | null; fcf_yield: number | null;
  peg: number | null; ps: number | null; pb: number | null;
  roe: number | null; roic: number | null; gross_margin: number | null; operating_margin: number | null;
  net_margin: number | null; debt_to_equity: number | null; current_ratio: number | null;
  revenue_growth: number | null; eps_growth: number | null; next_fy_eps: number | null; next_fy_eps_growth: number | null;
  strong_buy: number | null; buy: number | null; hold: number | null; sell: number | null; strong_sell: number | null;
  rating_mean: number | null; num_analysts: number | null;
  target_low: number | null; target_mean: number | null; target_median: number | null; target_high: number | null;
  target_avg_30d: number | null; target_avg_90d: number | null; target_avg_365d: number | null;
  target_n_30d: number | null; target_n_90d: number | null; target_n_365d: number | null;
  targets_raised_90d: number | null; targets_lowered_90d: number | null;
  upside: number | null; value_score: number; quality_score: number; analyst_score: number; composite: number;
  eligible: boolean; top_pick: boolean; rank: number | null;
  peer_group: string; peer_count: number; percentiles: Record<string, number>;
  flags: Flag[]; note: Note;
}

export interface Summary {
  headline: string; top_picks: number; eligible: number; scored: number; median_upside: number | null;
  best_overall: { ticker: string; name: string; composite: number } | null;
  top_sector: { name: string; count: number } | null;
  picks_by_sector: Record<string, number>;
}

export interface Dataset {
  schema: number; generated_at: string; as_of: string; sample: boolean; provider: string;
  universe_size: number; failed: string[];
  weights: { value: number; quality: number; analyst: number };
  config: { min_analysts: number; top_pick_min_upside: number; top_pick_max_rating: number;
    upside_cap: number; missing_score: number; min_sector_size: number };
  summary: Summary; market_note: { text: string; model: string } | null; stocks: Stock[];
}

/** [date, composite, price, mean target] */
export type HistoryPoint = [string, number, number | null, number | null];
export interface History { days: number; updated: string; series: Record<string, HistoryPoint[]> }
