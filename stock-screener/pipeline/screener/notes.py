"""Plain-English notes built only from the numbers in a stock's record.

Every sentence here restates a figure from the data. Nothing is looked up or inferred beyond it.
"""

from __future__ import annotations

from typing import Any

from . import config as C
from .util import num


def _p(x: float) -> str:
    return f"{x * 100:+.0f}%" if x < 0 else f"{x * 100:.0f}%"


def _m(x: float) -> str:
    return f"{x:.1f}×"


def _usd(x: float) -> str:
    return f"${x:,.2f}"


def target_trend(s: dict) -> dict[str, Any] | None:
    """Compare the recent average target with the 365-day average."""
    old = num(s.get("target_avg_365d"))
    recent = num(s.get("target_avg_30d")) or num(s.get("target_avg_90d"))
    window = "30" if num(s.get("target_avg_30d")) else "90"
    if not old or not recent:
        return None
    change = recent / old - 1
    direction = "raised" if change > C.TREND_THRESHOLD else "cut" if change < -C.TREND_THRESHOLD else "flat"
    return {"direction": direction, "change": round(change, 4), "window": int(window)}


def build_note(s: dict) -> dict[str, Any]:
    pos: list[str] = []
    watch: list[str] = []
    peers = s.get("peer_group") or "peers"
    peer_txt = f"{peers} peers" if peers != "All stocks" else "the screened universe"
    pct = s.get("percentiles", {})

    fpe = num(s.get("forward_pe"))
    if fpe is not None and fpe <= 0:
        watch.append("forward earnings estimate is negative (loss-making)")
    elif fpe is not None and pct.get("forward_pe", 0) >= 70:
        pos.append(f"{_m(fpe)} forward earnings, cheaper than {pct['forward_pe']}% of {peer_txt}")
    elif fpe is not None and pct.get("forward_pe", 100) <= 20:
        watch.append(f"{_m(fpe)} forward earnings, pricier than most {peer_txt}")

    fcf = num(s.get("fcf_yield"))
    if fcf is not None and fcf >= 0.06:
        pos.append(f"free-cash-flow yield of {_p(fcf)}")
    elif fcf is not None and fcf < 0:
        watch.append("negative free cash flow")

    om = num(s.get("operating_margin"))
    if om is not None and pct.get("operating_margin", 0) >= 75 and om > 0:
        pos.append(f"operating margin of {_p(om)}, top quartile among {peer_txt}")
    elif om is not None and om < 0:
        watch.append(f"operating margin of {_p(om)}")

    roe = num(s.get("roe"))
    if roe is not None and roe >= 0.20:
        pos.append(f"return on equity of {_p(roe)}")

    rg = num(s.get("revenue_growth"))
    if rg is not None and rg >= 0.10:
        pos.append(f"revenue up {_p(rg)} y/y")
    elif rg is not None and rg < 0:
        watch.append(f"revenue down {_p(abs(rg))} y/y")

    eg = num(s.get("eps_growth"))
    if eg is not None and eg >= 0.15:
        pos.append(f"EPS up {_p(eg)} y/y")
    elif eg is not None and eg < -0.10:
        watch.append(f"EPS down {_p(abs(eg))} y/y")

    ng = num(s.get("next_fy_eps_growth"))
    if ng is not None and ng >= 0.15:
        pos.append(f"next-year EPS expected to grow {_p(ng)}")
    elif ng is not None and ng < 0:
        watch.append(f"next-year EPS expected to fall {_p(abs(ng))}")

    de = num(s.get("debt_to_equity"))
    if de is not None and de > C.HIGH_LEVERAGE_DE and s.get("sector") not in C.LEVERAGE_EXEMPT_SECTORS:
        watch.append(f"debt/equity of {_m(de)}")

    cr = num(s.get("current_ratio"))
    if cr is not None and cr < 1.0 and s.get("sector") not in C.LEVERAGE_EXEMPT_SECTORS:
        watch.append(f"current ratio of {cr:.2f} (short-term liabilities exceed assets)")

    n = num(s.get("num_analysts"))
    bulls = (num(s.get("strong_buy")) or 0) + (num(s.get("buy")) or 0)
    bears = (num(s.get("sell")) or 0) + (num(s.get("strong_sell")) or 0)
    if n and n < C.MIN_ANALYSTS:
        watch.append(f"only {int(n)} analyst{'s' if n != 1 else ''} cover it (needs {C.MIN_ANALYSTS})")
    rated = bulls + bears + (num(s.get("hold")) or 0)
    if rated and bulls / rated >= 0.7:
        pos.append(f"{int(bulls)} of {int(rated)} analysts rate it Buy or better")
    if rated and bears / rated >= 0.25:
        watch.append(f"{int(bears)} of {int(rated)} analysts rate it Sell")

    up = num(s.get("upside"))
    if up is not None and up >= C.EXTREME_UPSIDE:
        watch.append(f"mean target implies {_p(up)} upside, which is unusually high: check the data")
    lo, hi, tm = num(s.get("target_low")), num(s.get("target_high")), num(s.get("target_mean"))
    if lo is not None and hi is not None and tm and (hi - lo) / tm > C.DISAGREE_SPREAD:
        watch.append(f"targets range widely, from {_usd(lo)} to {_usd(hi)}")

    trend = target_trend(s)
    tsent = None
    if trend:
        recent = num(s.get(f"target_avg_{trend['window']}d"))
        old = num(s.get("target_avg_365d"))
        if trend["direction"] == "raised":
            tsent = (f"Targets have been raised: the {trend['window']}-day average ({_usd(recent)}) is "
                     f"{_p(trend['change'])} above the 1-year average ({_usd(old)}).")
        elif trend["direction"] == "cut":
            tsent = (f"Targets have been cut: the {trend['window']}-day average ({_usd(recent)}) is "
                     f"{_p(abs(trend['change']))} below the 1-year average ({_usd(old)}).")
        else:
            tsent = f"Targets are steady: recent and 1-year averages are within {C.TREND_THRESHOLD:.0%}."

    parts = []
    if up is not None and tm:
        parts.append(f"The mean 12-month target of {_usd(tm)} is {_p(up)} "
                     f"{'above' if up >= 0 else 'below'} today's price.")
    if pos:
        parts.append("Positives: " + "; ".join(pos[:4]) + ".")
    if watch:
        parts.append("Watch: " + "; ".join(watch[:4]) + ".")
    if tsent:
        parts.append(tsent)
    return {"positives": pos, "watch": watch, "targets": tsent, "trend": trend, "text": " ".join(parts)}
