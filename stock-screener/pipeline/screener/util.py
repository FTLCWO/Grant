"""Small numeric helpers shared by providers and scoring."""

from __future__ import annotations

import math
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from typing import Any


def num(x: Any) -> float | None:
    """Coerce to a finite float, else None."""
    if x is None or isinstance(x, bool):
        return None
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def clean(obj: Any) -> Any:
    """Recursively replace NaN/inf with None so the JSON is strict."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    if hasattr(obj, "item") and not isinstance(obj, (str, bytes)):  # numpy scalars
        try:
            return clean(obj.item())
        except (TypeError, ValueError):
            return obj
    return obj


def target_windows(events: Iterable[tuple[date, str, float | None, str | None]], today: date) -> dict:
    """Average price target published in the last 30/90/365 days.

    events: (published date, firm, price target, action) tuples. Within each window only the most
    recent target from each firm counts, so a firm that updates often is not over-weighted.
    """
    evs = [(d, f or "?", num(t), (a or "").lower()) for d, f, t, a in events]
    evs = [e for e in evs if e[2] is not None and e[2] > 0]
    evs.sort(key=lambda e: e[0])
    out: dict[str, Any] = {}
    for days in (30, 90, 365):
        cutoff = today - timedelta(days=days)
        latest: dict[str, float] = {}
        for d, firm, t, _ in evs:
            if d >= cutoff:
                latest[firm] = t
        out[f"target_avg_{days}d"] = round(sum(latest.values()) / len(latest), 2) if latest else None
        out[f"target_n_{days}d"] = len(latest)
    cutoff90 = today - timedelta(days=90)
    out["targets_raised_90d"] = sum(1 for d, _, _, a in evs if d >= cutoff90 and a.startswith("rais"))
    out["targets_lowered_90d"] = sum(1 for d, _, _, a in evs if d >= cutoff90 and a.startswith("lower"))
    return out


def to_date(x: Any) -> date | None:
    if x is None:
        return None
    if isinstance(x, datetime):
        return x.date()
    if isinstance(x, date):
        return x
    if hasattr(x, "to_pydatetime"):
        return x.to_pydatetime().date()
    try:
        return datetime.fromisoformat(str(x)[:19]).date()
    except ValueError:
        return None
