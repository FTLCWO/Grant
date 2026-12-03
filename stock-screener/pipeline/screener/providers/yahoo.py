"""Yahoo Finance via yfinance (free, no key)."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..universe import Constituent
from ..util import num, target_windows, to_date
from .base import Provider

log = logging.getLogger(__name__)


class YahooProvider(Provider):
    name = "yfinance"
    max_workers = 4
    min_interval = 0.35

    def __init__(self) -> None:
        super().__init__()
        import yfinance  # imported lazily so tests never need it

        self.yf = yfinance

    def fetch(self, c: Constituent) -> dict[str, Any]:
        t = self.yf.Ticker(c.ticker)
        info = t.info or {}
        price = num(info.get("currentPrice")) or num(info.get("regularMarketPrice"))
        mcap = num(info.get("marketCap"))
        fcf = num(info.get("freeCashflow"))
        de = num(info.get("debtToEquity"))
        rec: dict[str, Any] = {
            "price": price,
            "market_cap": mcap,
            "forward_pe": num(info.get("forwardPE")),
            "trailing_pe": num(info.get("trailingPE")),
            "ev_ebitda": num(info.get("enterpriseToEbitda")),
            "fcf_yield": fcf / mcap if fcf is not None and mcap else None,
            "peg": num(info.get("trailingPegRatio")) or num(info.get("pegRatio")),
            "ps": num(info.get("priceToSalesTrailing12Months")),
            "pb": num(info.get("priceToBook")),
            "roe": num(info.get("returnOnEquity")),
            "roic": None,  # not published by Yahoo
            "gross_margin": num(info.get("grossMargins")),
            "operating_margin": num(info.get("operatingMargins")),
            "net_margin": num(info.get("profitMargins")),
            "debt_to_equity": de / 100 if de is not None else None,  # Yahoo reports percent
            "current_ratio": num(info.get("currentRatio")),
            "revenue_growth": num(info.get("revenueGrowth")),
            "eps_growth": num(info.get("earningsGrowth")),
            "rating_mean": num(info.get("recommendationMean")),
            "num_analysts": num(info.get("numberOfAnalystOpinions")),
            "target_low": num(info.get("targetLowPrice")),
            "target_mean": num(info.get("targetMeanPrice")),
            "target_median": num(info.get("targetMedianPrice")),
            "target_high": num(info.get("targetHighPrice")),
        }
        try:
            est = t.earnings_estimate
            if est is not None and "+1y" in est.index:
                rec["next_fy_eps"] = num(est.loc["+1y", "avg"])
                rec["next_fy_eps_growth"] = num(est.loc["+1y", "growth"])
        except Exception as e:  # noqa: BLE001
            log.debug("%s estimates: %s", c.ticker, e)
        try:
            rs = t.recommendations_summary
            if rs is not None and len(rs):
                row = rs[rs["period"] == "0m"].iloc[0] if "period" in rs else rs.iloc[0]
                for src, dst in [("strongBuy", "strong_buy"), ("buy", "buy"), ("hold", "hold"),
                                 ("sell", "sell"), ("strongSell", "strong_sell")]:
                    rec[dst] = num(row.get(src))
        except Exception as e:  # noqa: BLE001
            log.debug("%s recs: %s", c.ticker, e)
        try:
            ud = t.upgrades_downgrades
            if ud is not None and len(ud) and "currentPriceTarget" in ud.columns:
                events = [
                    (to_date(idx), r.get("Firm"), r.get("currentPriceTarget"), r.get("priceTargetAction"))
                    for idx, r in ud.iterrows()
                ]
                rec.update(target_windows([e for e in events if e[0]], date.today()))
        except Exception as e:  # noqa: BLE001
            log.debug("%s upgrades: %s", c.ticker, e)
        return rec
