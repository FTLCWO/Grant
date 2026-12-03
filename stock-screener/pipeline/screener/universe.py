"""S&P 500 + S&P MidCap 400 constituents from Wikipedia."""

from __future__ import annotations

import io
import logging
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd
import requests

log = logging.getLogger(__name__)

SOURCES = {
    "S&P 500": "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
    "S&P 400": "https://en.wikipedia.org/wiki/List_of_S%26P_400_companies",
}
USER_AGENT = "ValueScreenerDaily/1.0 (static site data pipeline)"


@dataclass(frozen=True)
class Constituent:
    ticker: str
    name: str
    sector: str
    sub_industry: str
    index: str


def _pick(df: pd.DataFrame, *candidates: str) -> str:
    for col in df.columns:
        if any(c.lower() == str(col).strip().lower() for c in candidates):
            return col
    for col in df.columns:
        if any(c.lower() in str(col).strip().lower() for c in candidates):
            return col
    raise KeyError(f"none of {candidates} in {list(df.columns)}")


def parse_constituents(html: str, index: str) -> list[Constituent]:
    """Find the constituents table in a Wikipedia page and normalise it."""
    for df in pd.read_html(io.StringIO(html)):
        cols = " ".join(str(c) for c in df.columns).lower()
        if ("symbol" in cols or "ticker" in cols) and "sector" in cols:
            sym = _pick(df, "Symbol", "Ticker symbol", "Ticker")
            name = _pick(df, "Security", "Company")
            sector = _pick(df, "GICS Sector", "Sector")
            try:
                sub = _pick(df, "GICS Sub-Industry", "Sub-Industry")
            except KeyError:
                sub = None
            out = []
            for _, row in df.iterrows():
                t = str(row[sym]).strip().upper()
                if not t or t == "NAN":
                    continue
                out.append(Constituent(
                    ticker=t.replace(".", "-"),  # BRK.B -> BRK-B (Yahoo style)
                    name=str(row[name]).strip(),
                    sector=str(row[sector]).strip(),
                    sub_industry=str(row[sub]).strip() if sub is not None else "",
                    index=index,
                ))
            if len(out) > 100:
                return out
    raise ValueError(f"constituents table not found for {index}")


def fetch_universe(retries: int = 3) -> list[Constituent]:
    seen: dict[str, Constituent] = {}
    for index, url in SOURCES.items():
        last: Exception | None = None
        for attempt in range(retries):
            try:
                r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
                r.raise_for_status()
                for c in parse_constituents(r.text, index):
                    seen.setdefault(c.ticker, c)
                last = None
                break
            except Exception as e:  # noqa: BLE001
                last = e
                log.warning("universe %s attempt %d failed: %s", index, attempt + 1, e)
                time.sleep(2 ** attempt)
        if last is not None:
            raise RuntimeError(f"could not load {index} constituents: {last}") from last
    return list(seen.values())


def save_cache(universe: list[Constituent], path: Path) -> None:
    pd.DataFrame([asdict(c) for c in universe]).to_csv(path, index=False)


def load_cache(path: Path) -> list[Constituent]:
    df = pd.read_csv(path, dtype=str).fillna("")
    return [Constituent(**row) for row in df.to_dict("records")]
