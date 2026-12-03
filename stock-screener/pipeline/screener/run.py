"""Run the daily screen.

    python -m screener.run                      # real data (Yahoo, or FMP if FMP_API_KEY is set)
    python -m screener.run --provider fake --universe fake --sample   # offline sample data
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from . import config as C
from . import history
from .market_note import write_note
from .providers import Provider, get_provider
from .scoring import score_universe, summarize
from .universe import Constituent, fetch_universe, load_cache, save_cache
from .util import clean

log = logging.getLogger("screener")
DEFAULT_OUT = Path(__file__).resolve().parents[2] / "data"


class TooManyFailures(RuntimeError):
    pass


def write_json(path: Path, obj: Any, indent: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(clean(obj), allow_nan=False, indent=indent, separators=(",", ":")
                              if indent is None else None, ensure_ascii=False))
    os.replace(tmp, path)


def get_universe(kind: str, out: Path) -> list[Constituent]:
    if kind == "fake":
        from .providers.fake import fake_universe
        return fake_universe()
    cache = out / "universe.csv"
    try:
        uni = fetch_universe()
        save_cache(uni, cache)
        return uni
    except Exception as e:  # noqa: BLE001
        if cache.exists():
            log.error("Universe download failed (%s); using cached list from %s", e, cache)
            return load_cache(cache)
        raise


def run(
    provider: Provider,
    universe: list[Constituent],
    out: Path,
    as_of: date | None = None,
    sample: bool = False,
    ai: bool = True,
) -> dict[str, Any]:
    as_of = as_of or date.today()
    started = datetime.now(UTC)
    log.info("Fetching %d tickers with %s", len(universe), provider.name)

    def progress(i: int, n: int) -> None:
        if i % 50 == 0 or i == n:
            log.info("  %d/%d", i, n)

    records, failed = provider.fetch_all(universe, progress)
    rate = len(failed) / max(1, len(universe))
    if rate > C.MAX_FAILURE_RATE:
        raise TooManyFailures(
            f"{len(failed)} of {len(universe)} tickers failed ({rate:.0%} > {C.MAX_FAILURE_RATE:.0%}). "
            "Keeping the previous data. First failures: " + ", ".join(failed[:20]))

    stocks = score_universe(universe, records)
    summary = summarize(stocks)
    note = write_note(summary, stocks) if ai else None

    payload = {
        "schema": 1,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "as_of": as_of.isoformat(),
        "sample": sample,
        "provider": provider.name,
        "duration_s": round((datetime.now(UTC) - started).total_seconds(), 1),
        "universe_size": len(universe),
        "failed": failed,
        "weights": C.WEIGHTS,
        "config": {
            "min_analysts": C.MIN_ANALYSTS, "top_pick_min_upside": C.TOP_PICK_MIN_UPSIDE,
            "top_pick_max_rating": C.TOP_PICK_MAX_RATING, "upside_cap": C.UPSIDE_CAP,
            "missing_score": C.MISSING_SCORE, "min_sector_size": C.MIN_SECTOR_SIZE,
        },
        "summary": summary,
        "market_note": note,
        "stocks": stocks,
    }
    write_json(out / "runs" / f"{as_of.isoformat()}.json", payload)
    write_json(out / "latest.json", payload)
    hist = history.update(history.load(out / "history.json"), stocks, as_of)
    write_json(out / "history.json", hist)
    runs = sorted((out / "runs").glob("*.json"))
    for old in runs[: -C.RUNS_TO_KEEP]:
        old.unlink()
    log.info("%s. %d scored, %d failed.", summary["headline"], len(stocks), len(failed))
    return payload


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", default="auto", choices=["auto", "yfinance", "fmp", "fake"])
    ap.add_argument("--universe", default="wikipedia", choices=["wikipedia", "fake"])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--limit", type=int, help="only the first N tickers (for quick tests)")
    ap.add_argument("--as-of", type=date.fromisoformat, help="override the run date (YYYY-MM-DD)")
    ap.add_argument("--sample", action="store_true", help="mark output as sample data")
    ap.add_argument("--no-ai", action="store_true", help="skip the Claude market note")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)

    universe = get_universe(a.universe, a.out)
    if a.limit:
        universe = universe[: a.limit]
    provider = get_provider(a.provider)
    if a.as_of and a.provider == "fake":
        provider.today = a.as_of  # type: ignore[attr-defined]
    try:
        run(provider, universe, a.out, as_of=a.as_of, sample=a.sample, ai=not a.no_ai)
    except TooManyFailures as e:
        log.error("::error::%s", e)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
