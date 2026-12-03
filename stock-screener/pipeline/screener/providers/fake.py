"""Deterministic offline provider for tests and the sample data set.

Companies are fictional and the numbers are random: nothing here describes a real stock.
"""

from __future__ import annotations

import hashlib
import random
from datetime import date, timedelta
from typing import Any

from ..universe import Constituent
from ..util import target_windows
from .base import Provider

SECTORS = {
    "Information Technology": ["Semiconductors", "Application Software", "IT Consulting"],
    "Health Care": ["Pharmaceuticals", "Health Care Equipment", "Managed Health Care"],
    "Financials": ["Regional Banks", "Asset Management", "Property & Casualty Insurance"],
    "Consumer Discretionary": ["Restaurants", "Homebuilding", "Apparel Retail"],
    "Industrials": ["Aerospace & Defense", "Industrial Machinery", "Trucking"],
    "Communication Services": ["Interactive Media", "Broadcasting"],
    "Consumer Staples": ["Packaged Foods", "Household Products"],
    "Energy": ["Oil & Gas Exploration", "Oil & Gas Equipment"],
    "Utilities": ["Electric Utilities", "Multi-Utilities"],
    "Real Estate": ["Industrial REITs", "Data Center REITs"],
    "Materials": ["Specialty Chemicals", "Construction Materials"],
}
SECTOR_SIZES = {
    "Information Technology": 18, "Health Care": 14, "Financials": 14, "Consumer Discretionary": 12,
    "Industrials": 14, "Communication Services": 6, "Consumer Staples": 9, "Energy": 8,
    "Utilities": 8, "Real Estate": 8, "Materials": 9,
}
_A = ["Northwind", "Bluefin", "Cedar", "Halcyon", "Ironbark", "Juniper", "Keystone", "Lumen", "Meridian",
      "Nimbus", "Orchard", "Pinnacle", "Quarry", "Redwood", "Summit", "Tidewater", "Umber", "Vantage",
      "Willow", "Xenon", "Yarrow", "Zephyr", "Aster", "Basalt", "Cobalt", "Dune", "Ember", "Fjord",
      "Granite", "Harbor", "Indigo", "Jasper", "Kestrel", "Larch", "Mosaic", "Nova", "Onyx", "Prairie"]
_B = {"Information Technology": "Systems", "Health Care": "Therapeutics", "Financials": "Bancorp",
      "Consumer Discretionary": "Brands", "Industrials": "Industries", "Communication Services": "Media",
      "Consumer Staples": "Foods", "Energy": "Energy", "Utilities": "Power", "Real Estate": "Realty",
      "Materials": "Materials"}
# (forward P/E, EV/EBITDA, P/S, operating margin) medians by sector, to keep numbers plausible.
_PROFILE = {
    "Information Technology": (26, 19, 6.5, 0.24), "Health Care": (18, 14, 3.5, 0.16),
    "Financials": (12, 9, 2.8, 0.30), "Consumer Discretionary": (19, 12, 1.6, 0.11),
    "Industrials": (20, 14, 2.2, 0.14), "Communication Services": (17, 10, 2.5, 0.18),
    "Consumer Staples": (19, 13, 1.8, 0.12), "Energy": (11, 6, 1.3, 0.15),
    "Utilities": (16, 11, 2.4, 0.22), "Real Estate": (30, 18, 7.5, 0.30), "Materials": (16, 10, 1.7, 0.13),
}


def fake_universe(seed: int = 7) -> list[Constituent]:
    rng = random.Random(seed)
    out: list[Constituent] = []
    used: set[str] = set()
    names = list(_A)
    rng.shuffle(names)
    i = 0
    for sector, n in SECTOR_SIZES.items():
        for k in range(n):
            word = names[i % len(names)]
            i += 1
            tick = (word[:3] + sector[0] + "XYZQ"[k % 4]).upper()[:4]
            while tick in used:
                tick = tick[:3] + chr(65 + rng.randrange(26))
            used.add(tick)
            out.append(Constituent(
                ticker=tick, name=f"{word} {_B[sector]}", sector=sector,
                sub_industry=SECTORS[sector][k % len(SECTORS[sector])],
                index="S&P 500" if rng.random() < 0.55 else "S&P 400",
            ))
    return out


class FakeProvider(Provider):
    name = "fake"
    max_workers = 8
    min_interval = 0.0

    def __init__(self, fail: set[str] | None = None, overrides: dict[str, dict] | None = None,
                 today: date | None = None, drift: float = 0.0) -> None:
        super().__init__()
        self.fail = fail or set()
        self.overrides = overrides or {}
        self.today = today or date.today()
        self.drift = drift  # nudges prices so consecutive runs differ

    def fetch_with_retry(self, c: Constituent, retries: int = 0) -> dict[str, Any]:
        return super().fetch_with_retry(c, retries=0)

    def fetch(self, c: Constituent) -> dict[str, Any]:
        if c.ticker in self.fail:
            raise ConnectionError("simulated outage")
        seed = int(hashlib.sha256(c.ticker.encode()).hexdigest()[:12], 16)
        r = random.Random(seed)
        pe0, ev0, ps0, om0 = _PROFILE.get(c.sector, (18, 12, 2.0, 0.15))
        price = round(r.lognormvariate(4.3, 0.7) * (1 + self.drift * r.uniform(-1, 1)), 2)
        cheap = r.lognormvariate(0, 0.35)  # <1 cheaper than sector, >1 richer
        loss = r.random() < 0.06
        fpe = -r.uniform(5, 40) if loss else pe0 * cheap * r.uniform(0.85, 1.15)
        eps_g = r.gauss(0.08, 0.2)
        rev_g = r.gauss(0.06, 0.09)
        n = int(r.choice([1, 3, 4] + list(range(6, 40))))
        mean = round(min(4.2, max(1.1, r.gauss(2.15, 0.45))), 2)
        # Analysts' targets loosely follow their ratings.
        up = max(-0.25, r.gauss(0.30 - (mean - 1.0) * 0.15, 0.14))
        if r.random() < 0.03:
            up = r.uniform(1.0, 1.5)  # occasional extreme target
        tmean = price * (1 + up)
        spread = abs(r.gauss(0.45, 0.25))
        counts = self._counts(r, n, mean)
        trend = r.gauss(0, 0.08)
        events = []
        for _ in range(max(n * 2, 3)):
            age = r.randrange(0, 365)
            # older targets differ from today's by `trend`
            t = tmean * (1 - trend * age / 365) * r.uniform(0.9, 1.1)
            act = "Raises" if r.random() < 0.5 + trend * 3 else "Lowers"
            events.append((self.today - timedelta(days=age), f"Firm{r.randrange(n + 1)}", t, act))
        rec = {
            "price": price,
            "market_cap": round(r.lognormvariate(23.5, 1.1)),
            "forward_pe": round(fpe, 2),
            "trailing_pe": None if loss else round(fpe * r.uniform(1.0, 1.35), 2),
            "ev_ebitda": round(-r.uniform(2, 30) if loss and r.random() < .5 else ev0 * cheap
                               * r.uniform(.8, 1.2), 2),
            "fcf_yield": round(r.gauss(0.045 / cheap, 0.02), 4),
            "peg": None if r.random() < 0.15 else round(fpe / max(1.0, eps_g * 100) if eps_g > 0
                                                         else -1.0, 2),
            "ps": round(ps0 * cheap * r.uniform(0.7, 1.3), 2),
            "pb": round(r.lognormvariate(1.0, 0.6), 2),
            "roe": round(r.gauss(0.17, 0.12), 4),
            "roic": round(r.gauss(0.11, 0.07), 4),
            "gross_margin": round(min(0.9, max(0.05, r.gauss(om0 + 0.25, 0.1))), 4),
            "operating_margin": round(-r.uniform(0.02, 0.2) if loss else r.gauss(om0, 0.06), 4),
            "net_margin": round(-r.uniform(0.02, 0.25) if loss else r.gauss(om0 * 0.75, 0.05), 4),
            "debt_to_equity": None if r.random() < 0.08 else round(r.lognormvariate(-0.3, 0.8), 2),
            "current_ratio": None if c.sector == "Financials" else round(r.lognormvariate(0.35, 0.4), 2),
            "revenue_growth": round(rev_g, 4),
            "eps_growth": round(eps_g, 4),
            "next_fy_eps": round(price / fpe, 2) if fpe else None,
            "next_fy_eps_growth": round(r.gauss(0.10, 0.12), 4),
            **counts,
            "rating_mean": mean,
            "num_analysts": n,
            "target_low": round(tmean * (1 - spread / 2), 2),
            "target_mean": round(tmean, 2),
            "target_median": round(tmean * r.uniform(0.97, 1.03), 2),
            "target_high": round(tmean * (1 + spread / 2), 2),
        }
        rec.update(target_windows(events, self.today))
        rec.update(self.overrides.get(c.ticker, {}))
        return rec

    @staticmethod
    def _counts(r: random.Random, n: int, mean: float) -> dict[str, int]:
        weights = [max(0.01, 1.6 - abs(mean - (i + 1))) for i in range(5)]
        counts = [0] * 5
        for _ in range(n):
            counts[r.choices(range(5), weights)[0]] += 1
        return dict(zip(["strong_buy", "buy", "hold", "sell", "strong_sell"], counts))
