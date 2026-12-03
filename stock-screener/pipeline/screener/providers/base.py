"""Provider interface and the normalised record every provider returns."""

from __future__ import annotations

import logging
import random
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from ..universe import Constituent

log = logging.getLogger(__name__)

# Every record carries these keys (None when unknown). Ratios are fractions: 0.25 = 25%.
FIELDS = [
    "price", "market_cap",
    "forward_pe", "trailing_pe", "ev_ebitda", "fcf_yield", "peg", "ps", "pb",
    "roe", "roic", "gross_margin", "operating_margin", "net_margin",
    "debt_to_equity", "current_ratio", "revenue_growth", "eps_growth",
    "next_fy_eps", "next_fy_eps_growth",
    "strong_buy", "buy", "hold", "sell", "strong_sell", "rating_mean", "num_analysts",
    "target_low", "target_mean", "target_median", "target_high",
    "target_avg_30d", "target_avg_90d", "target_avg_365d",
    "target_n_30d", "target_n_90d", "target_n_365d",
    "targets_raised_90d", "targets_lowered_90d",
]


def empty_record() -> dict[str, Any]:
    return {k: None for k in FIELDS}


class Provider(ABC):
    name = "base"
    max_workers = 4
    min_interval = 0.25  # seconds between request starts, shared across threads

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._next = 0.0

    def throttle(self) -> None:
        with self._lock:
            now = time.monotonic()
            wait = self._next - now
            self._next = max(now, self._next) + self.min_interval
        if wait > 0:
            time.sleep(wait)

    @abstractmethod
    def fetch(self, c: Constituent) -> dict[str, Any]:
        """Return a record with FIELDS keys. Raise on failure."""

    def fetch_with_retry(self, c: Constituent, retries: int = 3) -> dict[str, Any]:
        delay = 2.0
        for attempt in range(retries + 1):
            try:
                self.throttle()
                rec = empty_record()
                rec.update(self.fetch(c))
                if rec.get("price") is None:
                    raise ValueError("no price")
                return rec
            except Exception as e:  # noqa: BLE001
                if attempt == retries:
                    raise
                log.debug("%s retry %d: %s", c.ticker, attempt + 1, e)
                time.sleep(delay + random.random())
                delay *= 2
        raise AssertionError("unreachable")

    def fetch_all(
        self, universe: list[Constituent], progress: Callable[[int, int], None] | None = None
    ) -> tuple[dict[str, dict], list[str]]:
        ok: dict[str, dict] = {}
        failed: list[str] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futs = {pool.submit(self.fetch_with_retry, c): c for c in universe}
            for i, fut in enumerate(as_completed(futs), 1):
                c = futs[fut]
                try:
                    ok[c.ticker] = fut.result()
                except Exception as e:  # noqa: BLE001
                    log.warning("FAILED %s: %s", c.ticker, e)
                    failed.append(c.ticker)
                if progress:
                    progress(i, len(universe))
        return ok, sorted(failed)
