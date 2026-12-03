"""Financial Modeling Prep (used when FMP_API_KEY is set).

Field names follow FMP's "stable" API. A full S&P 1500-style run needs a paid plan (the free tier
allows 250 calls/day). Any ticker FMP cannot serve falls back to Yahoo so a run never loses coverage.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

import requests

from ..universe import Constituent
from ..util import num, target_windows, to_date
from .base import Provider

log = logging.getLogger(__name__)
BASE = "https://financialmodelingprep.com/stable"


class FMPProvider(Provider):
    name = "fmp"
    max_workers = 4
    min_interval = 0.1

    def __init__(self, api_key: str) -> None:
        super().__init__()
        self.key = api_key
        self.session = requests.Session()
        self._yahoo = None

    def _get(self, path: str, **params: Any) -> Any:
        params["apikey"] = self.key
        r = self.session.get(f"{BASE}/{path}", params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def _first(self, path: str, **params: Any) -> dict:
        data = self._get(path, **params)
        if isinstance(data, list):
            return data[0] if data else {}
        return data or {}

    def fetch(self, c: Constituent) -> dict[str, Any]:
        try:
            return self._fetch_fmp(c)
        except Exception as e:  # noqa: BLE001
            log.info("%s: FMP failed (%s), falling back to Yahoo", c.ticker, e)
            if self._yahoo is None:
                from .yahoo import YahooProvider
                self._yahoo = YahooProvider()
            return self._yahoo.fetch(c)

    def _fetch_fmp(self, c: Constituent) -> dict[str, Any]:
        s = c.ticker
        q = self._first("quote", symbol=s)
        price = num(q.get("price"))
        if price is None:
            raise ValueError("no quote")
        ratios = self._first("ratios-ttm", symbol=s)
        km = self._first("key-metrics-ttm", symbol=s)
        growth = self._first("financial-growth", symbol=s, limit=1)
        grades = self._first("grades-consensus", symbol=s)
        ptc = self._first("price-target-consensus", symbol=s)
        est = self._get("analyst-estimates", symbol=s, period="annual", limit=10) or []

        counts = {k: num(grades.get(src)) for src, k in [
            ("strongBuy", "strong_buy"), ("buy", "buy"), ("hold", "hold"),
            ("sell", "sell"), ("strongSell", "strong_sell")]}
        n = sum(v for v in counts.values() if v) or None
        mean = None
        if n:
            mean = sum((i + 1) * (counts[k] or 0) for i, k in
                       enumerate(["strong_buy", "buy", "hold", "sell", "strong_sell"])) / n

        # Next fiscal year = first annual estimate dated after today.
        next_eps = next_growth = None
        future = sorted((e for e in est if (to_date(e.get("date")) or date.min) > date.today()),
                        key=lambda e: e.get("date"))
        if future:
            next_eps = num(future[0].get("epsAvg"))
            past = sorted((e for e in est if (to_date(e.get("date")) or date.max) <= date.today()),
                          key=lambda e: e.get("date"))
            base_eps = num(past[-1].get("epsAvg")) if past else None
            if next_eps is not None and base_eps:
                next_growth = (next_eps - base_eps) / abs(base_eps)

        rec: dict[str, Any] = {
            "price": price,
            "market_cap": num(q.get("marketCap")),
            "forward_pe": price / next_eps if next_eps else None,
            "trailing_pe": num(ratios.get("priceToEarningsRatioTTM")),
            "ev_ebitda": num(km.get("evToEBITDATTM")),
            "fcf_yield": num(km.get("freeCashFlowYieldTTM")),
            "peg": num(ratios.get("priceToEarningsGrowthRatioTTM")),
            "ps": num(ratios.get("priceToSalesRatioTTM")),
            "pb": num(ratios.get("priceToBookRatioTTM")),
            "roe": num(km.get("returnOnEquityTTM")),
            "roic": num(km.get("returnOnInvestedCapitalTTM")),
            "gross_margin": num(ratios.get("grossProfitMarginTTM")),
            "operating_margin": num(ratios.get("operatingProfitMarginTTM")),
            "net_margin": num(ratios.get("netProfitMarginTTM")),
            "debt_to_equity": num(ratios.get("debtToEquityRatioTTM")),
            "current_ratio": num(ratios.get("currentRatioTTM")),
            "revenue_growth": num(growth.get("revenueGrowth")),
            "eps_growth": num(growth.get("epsgrowth")),
            "next_fy_eps": next_eps,
            "next_fy_eps_growth": next_growth,
            **counts,
            "rating_mean": mean,
            "num_analysts": n,
            "target_low": num(ptc.get("targetLow")),
            "target_mean": num(ptc.get("targetConsensus")),
            "target_median": num(ptc.get("targetMedian")),
            "target_high": num(ptc.get("targetHigh")),
        }
        try:
            news = self._get("price-target-news", symbol=s, limit=100) or []
            events = [(to_date(n.get("publishedDate")), n.get("analystCompany"), n.get("priceTarget"),
                       None) for n in news]
            rec.update(target_windows([e for e in events if e[0]], date.today()))
        except Exception as e:  # noqa: BLE001
            log.debug("%s price-target-news: %s", s, e)
        return rec
