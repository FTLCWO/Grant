"""Optional AI-written market note from Claude (needs ANTHROPIC_API_KEY)."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

log = logging.getLogger(__name__)
MODEL = "claude-opus-5-5"

SYSTEM = (
    "You write a short daily note for a stock-screening web page. Use only the figures in the JSON "
    "you are given. Do not mention news, events, macro conditions, company products or anything else "
    "that is not in the data, and do not give advice. Write 3 or 4 plain sentences (under 90 words), "
    "no headings, no bullet points, no markdown."
)


def write_note(summary: dict[str, Any], stocks: list[dict]) -> dict[str, Any] | None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
    except ImportError:
        log.warning("anthropic package not installed; skipping market note")
        return None
    picks = [s for s in stocks if s["top_pick"]][:12]
    facts = {
        "summary": summary,
        "top_picks": [{
            "ticker": s["ticker"], "name": s["name"], "sector": s["sector"],
            "composite": s["composite"], "upside_pct": round((s["upside"] or 0) * 100, 1),
            "rating_mean": s["rating_mean"], "analysts": s["num_analysts"],
            "flags": [f["label"] for f in s["flags"]],
            "target_trend": (s["note"].get("trend") or {}).get("direction"),
        } for s in picks],
    }
    try:
        client = anthropic.Anthropic()
        resp = client.beta.messages.create(
            model=MODEL,
            max_tokens=2000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low"},
            system=SYSTEM,
            messages=[{"role": "user", "content": "Today's screen results:\n" + json.dumps(facts)}],
        )
        if resp.stop_reason == "refusal":
            log.warning("market note declined")
            return None
        text = "".join(b.text for b in resp.content if b.type == "text").strip()
        return {"text": text, "model": resp.model} if text else None
    except anthropic.APIConnectionError as e:
        log.warning("market note: connection error: %s", e)
    except anthropic.APIStatusError as e:
        log.warning("market note: API error %s: %s", e.status_code, e.message)
    return None
