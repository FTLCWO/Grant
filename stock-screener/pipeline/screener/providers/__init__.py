"""Data providers. Each returns one normalised record per ticker (see base.FIELDS)."""

from __future__ import annotations

import os

from .base import Provider


def get_provider(name: str = "auto") -> Provider:
    if name == "auto":
        name = "fmp" if os.environ.get("FMP_API_KEY") else "yfinance"
    if name == "yfinance":
        from .yahoo import YahooProvider
        return YahooProvider()
    if name == "fmp":
        from .fmp import FMPProvider
        return FMPProvider(os.environ["FMP_API_KEY"])
    if name == "fake":
        from .fake import FakeProvider
        return FakeProvider()
    raise ValueError(f"unknown provider {name!r}")
