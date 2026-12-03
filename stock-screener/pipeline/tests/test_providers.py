"""Provider field mapping, using stand-ins shaped like yfinance's objects (no network)."""

from datetime import date

import pandas as pd

from screener.providers.yahoo import YahooProvider
from screener.universe import Constituent


class FakeTicker:
    def __init__(self, symbol):
        today = pd.Timestamp(date.today())
        self.info = {
            "currentPrice": 50.0, "marketCap": 1e10, "forwardPE": 12.5, "trailingPE": 15.0,
            "enterpriseToEbitda": 9.0, "freeCashflow": 6e8, "trailingPegRatio": 1.1,
            "priceToSalesTrailing12Months": 2.0, "priceToBook": 3.0, "returnOnEquity": 0.21,
            "grossMargins": 0.4, "operatingMargins": 0.2, "profitMargins": 0.15, "debtToEquity": 85.0,
            "currentRatio": 1.6, "revenueGrowth": 0.08, "earningsGrowth": 0.12, "recommendationMean": 1.9,
            "numberOfAnalystOpinions": 18, "targetLowPrice": 45.0, "targetMeanPrice": 62.0,
            "targetMedianPrice": 61.0, "targetHighPrice": 80.0,
        }
        self.earnings_estimate = pd.DataFrame(
            {"avg": [1.0, 1.1, 4.0, 4.6], "growth": [0.1, 0.1, 0.12, 0.15]}, index=["0q", "+1q", "0y", "+1y"])
        self.recommendations_summary = pd.DataFrame(
            [{"period": "0m", "strongBuy": 6, "buy": 8, "hold": 4, "sell": 0, "strongSell": 0},
             {"period": "-1m", "strongBuy": 5, "buy": 8, "hold": 5, "sell": 0, "strongSell": 0}])
        self.upgrades_downgrades = pd.DataFrame(
            [{"Firm": "A", "ToGrade": "Buy", "FromGrade": "Buy", "Action": "main",
              "priceTargetAction": "Raises",
              "currentPriceTarget": 65.0, "priorPriceTarget": 60.0},
             {"Firm": "B", "ToGrade": "Buy", "FromGrade": "Hold", "Action": "up",
              "priceTargetAction": "Raises",
              "currentPriceTarget": 70.0, "priorPriceTarget": 55.0},
             {"Firm": "C", "ToGrade": "Hold", "FromGrade": "Hold", "Action": "main",
              "priceTargetAction": "Lowers", "currentPriceTarget": 50.0, "priorPriceTarget": 52.0}],
            index=pd.DatetimeIndex([today - pd.Timedelta(days=d) for d in (3, 40, 200)], name="GradeDate"))


class FakeYF:
    Ticker = FakeTicker


def test_yahoo_mapping(monkeypatch):
    p = YahooProvider.__new__(YahooProvider)
    YahooProvider.__bases__[0].__init__(p)
    p.yf = FakeYF
    r = p.fetch(Constituent("ABC", "ABC Corp", "Industrials", "Machinery", "S&P 500"))
    assert r["price"] == 50.0
    assert r["fcf_yield"] == 0.06
    assert r["debt_to_equity"] == 0.85          # Yahoo's 85 (%) becomes 0.85x
    assert r["next_fy_eps"] == 4.6 and r["next_fy_eps_growth"] == 0.15
    assert (r["strong_buy"], r["buy"], r["hold"]) == (6, 8, 4)
    assert r["target_avg_30d"] == 65.0
    assert r["target_avg_90d"] == 67.5
    assert r["target_n_365d"] == 3
    assert r["targets_raised_90d"] == 2 and r["targets_lowered_90d"] == 0
    assert r["roic"] is None
