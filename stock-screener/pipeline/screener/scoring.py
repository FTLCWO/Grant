"""Sector-relative percentile scoring, eligibility, flags and the daily summary."""

from __future__ import annotations

import math
from dataclasses import asdict
from typing import Any

import pandas as pd

from . import config as C
from .notes import build_note
from .universe import Constituent
from .util import num

ALL = "All stocks"


def _pct(s: pd.Series, direction: str) -> pd.Series:
    """Percentile 0..1 where 1 is best. NaN stays NaN."""
    valid = s.dropna()
    out = pd.Series(float("nan"), index=s.index)
    n = len(valid)
    if n == 0:
        return out
    if n == 1:
        out[valid.index] = 0.5
        return out
    r = (valid.rank(method="average") - 1) / (n - 1)
    out[valid.index] = 1 - r if direction == "low" else r
    return out


def _metric_scores(df: pd.DataFrame, metric: str, direction: str, use_sector: pd.Series) -> pd.Series:
    vals = pd.to_numeric(df[metric], errors="coerce")
    nonpos = pd.Series(False, index=df.index)
    if metric in C.NEGATIVE_IS_EXPENSIVE:
        nonpos = vals.notna() & (vals <= 0)
        # Loss-makers rank behind the most expensive profitable stock ...
        vals = vals.where(~nonpos, float("inf") if direction == "low" else float("-inf"))
    uni = _pct(vals, direction)
    sec = vals.groupby(df["sector"]).transform(lambda s: _pct(s, direction))
    score = sec.where(use_sector, uni)
    score = score.fillna(C.MISSING_SCORE)
    score[nonpos] = 0.0  # ... and score as the most expensive
    return score


def _derive(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    price = pd.to_numeric(df["price"], errors="coerce")
    tmean = pd.to_numeric(df["target_mean"], errors="coerce")
    df["upside"] = tmean / price - 1
    df["upside_capped"] = df["upside"].clip(upper=C.UPSIDE_CAP)
    counts = df[["strong_buy", "buy", "hold", "sell", "strong_sell"]].apply(pd.to_numeric, errors="coerce")
    total = counts.sum(axis=1, min_count=1)
    from_counts = (counts.fillna(0) * [1, 2, 3, 4, 5]).sum(axis=1) / total
    df["rating_mean"] = pd.to_numeric(df["rating_mean"], errors="coerce").fillna(from_counts)
    df["num_analysts"] = pd.to_numeric(df["num_analysts"], errors="coerce").fillna(total)
    df["log_analysts"] = df["num_analysts"].apply(lambda n: math.log1p(n) if pd.notna(n) else float("nan"))
    return df


def score_universe(universe: list[Constituent], records: dict[str, dict]) -> list[dict[str, Any]]:
    rows = [{**asdict(c), **records[c.ticker]} for c in universe if c.ticker in records]
    if not rows:
        return []
    df = _derive(pd.DataFrame(rows).set_index("ticker", drop=False))
    sector_size = df.groupby("sector")["ticker"].transform("count")
    use_sector = sector_size >= C.MIN_SECTOR_SIZE

    pct: dict[str, pd.Series] = {}
    for group in (C.VALUE_METRICS, C.QUALITY_METRICS, C.ANALYST_METRICS):
        for m, d in group.items():
            pct[m] = _metric_scores(df, m, d, use_sector)

    def sub(group: dict) -> pd.Series:
        return pd.concat([pct[m] for m in group], axis=1).mean(axis=1) * 100

    df["value_score"] = sub(C.VALUE_METRICS)
    df["quality_score"] = sub(C.QUALITY_METRICS)
    df["analyst_score"] = sub(C.ANALYST_METRICS)
    w = C.WEIGHTS
    df["composite"] = (w["value"] * df["value_score"] + w["quality"] * df["quality_score"]
                       + w["analyst"] * df["analyst_score"])
    df["eligible"] = (df["num_analysts"].fillna(0) >= C.MIN_ANALYSTS) & df["upside"].notna()
    df["top_pick"] = (df["eligible"] & (df["upside"] >= C.TOP_PICK_MIN_UPSIDE)
                      & (df["rating_mean"] <= C.TOP_PICK_MAX_RATING))

    df = df.sort_values(["eligible", "composite"], ascending=[False, False])
    ranks, r = [], 0
    for e in df["eligible"]:
        if e:
            r += 1
        ranks.append(r if e else None)
    df["rank"] = ranks

    out = []
    for t, row in df.iterrows():
        s = {k: _py(v) for k, v in row.items()}
        s["peer_group"] = row["sector"] if use_sector[t] else ALL
        s["peer_count"] = int(sector_size[t]) if use_sector[t] else len(df)
        s["percentiles"] = {m: round(float(pct[m][t]) * 100) for m in pct}
        for k in ("value_score", "quality_score", "analyst_score", "composite"):
            s[k] = round(s[k], 1)
        for k in ("upside", "upside_capped"):
            s[k] = round(s[k], 4) if s[k] is not None else None
        s["rating_mean"] = round(s["rating_mean"], 2) if s["rating_mean"] is not None else None
        s.pop("log_analysts", None)
        s["flags"] = flags(s)
        s["note"] = build_note(s)
        out.append(s)
    return out


def _py(v: Any) -> Any:
    if isinstance(v, (bool, str)) or v is None:
        return v
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float):
        return v if math.isfinite(v) else None
    return v


def flags(s: dict) -> list[dict[str, str]]:
    f: list[dict[str, str]] = []

    def add(id_: str, label: str, tone: str) -> None:
        f.append({"id": id_, "label": label, "tone": tone})

    up = s.get("upside")
    mean = s.get("rating_mean")
    if s["value_score"] >= C.DEEP_VALUE_SCORE:
        add("deep_value", "Deep value", "good")
    if s["quality_score"] >= C.HIGH_QUALITY_SCORE:
        add("high_quality", "High quality", "good")
    if mean is not None and mean < C.STRONG_BUY_MEAN:
        add("strong_buy", "Strong Buy consensus", "good")
    if up is not None and up >= C.EXTREME_UPSIDE:
        add("extreme_upside", "Extreme upside: verify", "risk")
    elif up is not None and up >= C.BIG_UPSIDE:
        add("big_upside", "25%+ upside", "good")
    lo, hi, tm = num(s.get("target_low")), num(s.get("target_high")), num(s.get("target_mean"))
    if lo is not None and hi is not None and tm and (hi - lo) / tm > C.DISAGREE_SPREAD:
        add("disagree", "Analysts disagree", "risk")
    de = num(s.get("debt_to_equity"))
    if de is not None and de > C.HIGH_LEVERAGE_DE and s["sector"] not in C.LEVERAGE_EXEMPT_SECTORS:
        add("leverage", "High leverage", "risk")
    eg = num(s.get("eps_growth"))
    if s["value_score"] >= C.VALUE_TRAP_VALUE_SCORE and eg is not None and eg < C.VALUE_TRAP_EPS_DROP:
        add("value_trap", "Value-trap risk", "risk")
    return f


def summarize(stocks: list[dict]) -> dict[str, Any]:
    picks = [s for s in stocks if s["top_pick"]]
    eligible = [s for s in stocks if s["eligible"]]
    ups = sorted(s["upside"] for s in picks if s["upside"] is not None)
    median = None
    if ups:
        m = len(ups) // 2
        median = ups[m] if len(ups) % 2 else (ups[m - 1] + ups[m]) / 2
    best = eligible[0] if eligible else None
    by_sector: dict[str, int] = {}
    for s in picks:
        by_sector[s["sector"]] = by_sector.get(s["sector"], 0) + 1
    top_sector = max(by_sector.items(), key=lambda kv: (kv[1], kv[0])) if by_sector else None
    n = len(picks)
    return {
        "headline": f"{n} stock{'s' if n != 1 else ''} pass{'es' if n == 1 else ''} today's screen",
        "top_picks": n,
        "eligible": len(eligible),
        "scored": len(stocks),
        "median_upside": round(median, 4) if median is not None else None,
        "best_overall": ({"ticker": best["ticker"], "name": best["name"], "composite": best["composite"]}
                         if best else None),
        "top_sector": {"name": top_sector[0], "count": top_sector[1]} if top_sector else None,
        "picks_by_sector": dict(sorted(by_sector.items(), key=lambda kv: -kv[1])),
    }
