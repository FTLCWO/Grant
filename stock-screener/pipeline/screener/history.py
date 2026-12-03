"""Rolling per-stock history: [date, composite score, price, mean target]."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from . import config as C


def load(path: Path) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text())
    return {"days": C.HISTORY_DAYS, "updated": None, "series": {}}


def update(hist: dict[str, Any], stocks: list[dict], as_of: date) -> dict[str, Any]:
    today = as_of.isoformat()
    cutoff = (as_of - timedelta(days=C.HISTORY_DAYS)).isoformat()
    series: dict[str, list] = hist.get("series", {})
    for s in stocks:
        pts = [p for p in series.get(s["ticker"], []) if p[0] != today]
        pts.append([today, s["composite"], s["price"], s.get("target_mean")])
        series[s["ticker"]] = pts
    for t in list(series):
        series[t] = sorted((p for p in series[t] if p[0] >= cutoff), key=lambda p: p[0])
        if not series[t]:
            del series[t]
    return {"days": C.HISTORY_DAYS, "updated": today, "series": dict(sorted(series.items()))}
