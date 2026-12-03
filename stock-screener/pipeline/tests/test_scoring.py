import json
import math

from screener import config as C
from screener.providers.base import empty_record
from screener.scoring import flags, score_universe
from screener.universe import Constituent
from screener.util import clean, target_windows


def make(ticker, sector="Industrials", **kw):
    rec = empty_record()
    base = dict(price=100.0, forward_pe=18.0, ev_ebitda=12.0, fcf_yield=0.04, peg=2.0, ps=2.5, pb=3.0,
                roe=0.15, operating_margin=0.15, debt_to_equity=0.8, revenue_growth=0.05, eps_growth=0.06,
                next_fy_eps_growth=0.08, current_ratio=1.5, strong_buy=3, buy=5, hold=6, sell=1,
                strong_sell=0, rating_mean=2.3, num_analysts=15, target_low=90.0, target_mean=110.0,
                target_median=110.0, target_high=130.0)
    base.update(kw)
    rec.update(base)
    return Constituent(ticker, f"{ticker} Inc", sector, "Sub", "S&P 500"), rec


def build(*items):
    uni = [c for c, _ in items]
    recs = {c.ticker: r for c, r in items}
    return {s["ticker"]: s for s in score_universe(uni, recs)}


def peers(n=10, sector="Industrials"):
    # Average peers with a spread of values so ranks are meaningful.
    return [make(f"P{i}", sector, forward_pe=15 + i, ev_ebitda=10 + i * 0.5, ps=2 + i * 0.1,
                 peg=1.5 + i * 0.1, fcf_yield=0.03 + i * 0.001) for i in range(n)]


def test_cheap_strong_buy_ranks_first():
    cheap = make("CHEAP", forward_pe=8.0, ev_ebitda=5.0, fcf_yield=0.10, peg=0.7, ps=0.8,
                 roe=0.25, operating_margin=0.25, revenue_growth=0.12, eps_growth=0.15,
                 strong_buy=15, buy=5, hold=0, sell=0, strong_sell=0, rating_mean=1.2,
                 num_analysts=20, target_low=130, target_mean=150, target_high=170)
    out = build(cheap, *peers())
    assert out["CHEAP"]["rank"] == 1
    assert out["CHEAP"]["top_pick"]
    ids = {f["id"] for f in out["CHEAP"]["flags"]}
    assert {"deep_value", "strong_buy", "big_upside"} <= ids


def test_loss_makers_not_rated_cheap():
    loser = make("LOSS", forward_pe=-12.0, ev_ebitda=-8.0, peg=-0.5, ps=2.5)
    out = build(loser, *peers())
    p = out["LOSS"]["percentiles"]
    assert p["forward_pe"] == 0 and p["ev_ebitda"] == 0 and p["peg"] == 0
    # An identical company that is profitable, even at the most expensive multiples, scores higher.
    twin = make("TWIN", forward_pe=60.0, ev_ebitda=40.0, peg=5.0, ps=2.5)
    out_t = build(twin, loser, *peers())
    assert out_t["LOSS"]["value_score"] < out_t["TWIN"]["value_score"]
    # ... and so does a company with the same multiples simply missing.
    missing = make("MISS", forward_pe=None, ev_ebitda=None, peg=None)
    out2 = build(missing, loser, *peers())
    assert out2["MISS"]["value_score"] > out2["LOSS"]["value_score"]
    assert all(f["id"] != "deep_value" for f in out["LOSS"]["flags"])


def test_thin_coverage_is_ineligible():
    thin = make("THIN", forward_pe=6.0, strong_buy=3, buy=1, hold=0, sell=0, strong_sell=0,
                rating_mean=1.0, num_analysts=4, target_mean=200)
    out = build(thin, *peers())
    assert out["THIN"]["eligible"] is False
    assert out["THIN"]["rank"] is None
    assert out["THIN"]["top_pick"] is False
    ranked = [s for s in out.values() if s["rank"]]
    assert len(ranked) == 10


def test_small_sector_falls_back_to_universe():
    lonely = make("SOLO", sector="Utilities", forward_pe=10.0)
    out = build(lonely, *peers())
    assert out["SOLO"]["peer_group"] == "All stocks"
    assert out["P0"]["peer_group"] == "Industrials"
    # Ranked against all 11 stocks: cheapest forward P/E of the lot.
    assert out["SOLO"]["percentiles"]["forward_pe"] == 100


def test_missing_data_scores_mild_penalty():
    gap = make("GAP", roe=None)
    out = build(gap, *peers())
    assert out["GAP"]["percentiles"]["roe"] == round(C.MISSING_SCORE * 100)


def test_upside_is_capped_for_scoring():
    a = make("A", target_mean=170)   # 70% upside
    b = make("B", target_mean=300)   # 200% upside
    out = build(a, b, *peers())
    assert out["A"]["percentiles"]["upside_capped"] == out["B"]["percentiles"]["upside_capped"]
    assert any(f["id"] == "extreme_upside" for f in out["B"]["flags"])


def test_flags_leverage_and_value_trap():
    base = dict(value_score=75, quality_score=50, sector="Industrials", upside=0.1, rating_mean=2.0,
                target_low=50, target_high=150, target_mean=100, debt_to_equity=2.5, eps_growth=-0.2)
    ids = {f["id"] for f in flags(base)}
    assert {"leverage", "value_trap", "disagree"} <= ids
    bank = {**base, "sector": "Financials"}
    assert "leverage" not in {f["id"] for f in flags(bank)}


def test_rating_mean_from_counts_when_missing():
    x = make("X", rating_mean=None, num_analysts=None, strong_buy=10, buy=0, hold=0, sell=0, strong_sell=0)
    out = build(x, *peers())
    assert out["X"]["rating_mean"] == 1.0
    assert out["X"]["num_analysts"] == 10


def test_output_json_has_no_nan():
    weird = make("NAN", forward_pe=float("nan"), roe=float("inf"), target_high=None, eps_growth=None)
    out = build(weird, *peers())
    text = json.dumps(clean(list(out.values())), allow_nan=False)
    assert "NaN" not in text and "Infinity" not in text


def test_target_windows_one_per_firm():
    from datetime import date, timedelta
    today = date(2026, 6, 30)
    ev = [(today - timedelta(days=5), "A", 120, "Raises"),
          (today - timedelta(days=60), "A", 100, "Lowers"),   # superseded by A's newer target
          (today - timedelta(days=20), "B", 110, "Maintains"),
          (today - timedelta(days=200), "C", 80, "Lowers"),
          (today - timedelta(days=400), "D", 10, "Lowers")]    # too old
    w = target_windows(ev, today)
    assert w["target_avg_30d"] == 115.0
    assert w["target_avg_90d"] == 115.0
    assert math.isclose(w["target_avg_365d"], (120 + 110 + 80) / 3, rel_tol=1e-3)
    assert w["targets_raised_90d"] == 1 and w["targets_lowered_90d"] == 1
