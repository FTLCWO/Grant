"""End-to-end run against the fake provider: no network needed."""

import json
import socket
from datetime import date, timedelta

import pytest

from screener import run as runmod
from screener.providers.fake import FakeProvider, fake_universe


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def guard(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def _strict_load(path):
    def bad(x):
        raise ValueError(f"non-finite number {x}")
    return json.loads(path.read_text(), parse_constant=bad)


def test_full_run_writes_valid_files(tmp_path):
    uni = fake_universe()
    d = date(2026, 3, 2)
    payload = runmod.run(FakeProvider(today=d), uni, tmp_path, as_of=d)
    latest = _strict_load(tmp_path / "latest.json")
    assert (tmp_path / "runs" / "2026-03-02.json").exists()
    assert latest["as_of"] == "2026-03-02"
    assert len(latest["stocks"]) == len(uni)
    assert latest["summary"]["top_picks"] == sum(s["top_pick"] for s in latest["stocks"])
    ranks = [s["rank"] for s in latest["stocks"] if s["rank"]]
    assert ranks == list(range(1, len(ranks) + 1))
    for s in latest["stocks"]:
        assert 0 <= s["composite"] <= 100
        assert isinstance(s["note"]["text"], str)
        if s["top_pick"]:
            assert s["upside"] >= 0.15 and s["rating_mean"] <= 2.5 and s["num_analysts"] >= 5
    hist = _strict_load(tmp_path / "history.json")
    assert set(hist["series"]) == {s["ticker"] for s in latest["stocks"]}
    assert payload["market_note"] is None


def test_history_rolls_and_runs_pruned(tmp_path):
    uni = fake_universe()[:30]
    start = date(2026, 1, 1)
    for i in range(0, 120, 10):
        d = start + timedelta(days=i)
        runmod.run(FakeProvider(today=d, drift=i / 1000), uni, tmp_path, as_of=d)
    hist = _strict_load(tmp_path / "history.json")
    pts = hist["series"][uni[0].ticker]
    last = start + timedelta(days=110)
    assert pts[-1][0] == last.isoformat()
    assert all(p[0] >= (last - timedelta(days=90)).isoformat() for p in pts)
    assert len(list((tmp_path / "runs").glob("*.json"))) == 10
    # Re-running the same day replaces that day's point rather than duplicating it.
    runmod.run(FakeProvider(today=last), uni, tmp_path, as_of=last)
    pts2 = _strict_load(tmp_path / "history.json")["series"][uni[0].ticker]
    assert len(pts2) == len(pts)


def test_too_many_failures_keeps_previous_data(tmp_path):
    uni = fake_universe()
    d = date(2026, 3, 2)
    runmod.run(FakeProvider(today=d), uni, tmp_path, as_of=d)
    before = (tmp_path / "latest.json").read_text()
    fail = {c.ticker for c in uni[: len(uni) // 2 + 1]}
    with pytest.raises(runmod.TooManyFailures):
        runmod.run(FakeProvider(fail=fail), uni, tmp_path, as_of=d + timedelta(days=1))
    assert (tmp_path / "latest.json").read_text() == before
    assert not (tmp_path / "runs" / "2026-03-03.json").exists()


def test_some_failures_are_tolerated(tmp_path):
    uni = fake_universe()
    fail = {uni[0].ticker, uni[1].ticker}
    payload = runmod.run(FakeProvider(fail=fail), uni, tmp_path)
    assert sorted(payload["failed"]) == sorted(fail)
    assert len(payload["stocks"]) == len(uni) - 2


def test_cli_exit_code_on_mass_failure(tmp_path, monkeypatch):
    from screener import providers
    uni = fake_universe()
    monkeypatch.setattr(providers, "get_provider",
                        lambda name: FakeProvider(fail={c.ticker for c in uni}))
    monkeypatch.setattr(runmod, "get_provider", providers.get_provider)
    assert runmod.main(["--provider", "fake", "--universe", "fake", "--out", str(tmp_path), "--no-ai"]) == 2
    assert not (tmp_path / "latest.json").exists()


def test_wikipedia_parser():
    from screener.universe import parse_constituents
    rows = "".join(f"<tr><td>T{i}.B</td><td>Co {i}</td><td>Energy</td><td>Oil</td></tr>" for i in range(150))
    html = ("<table><tr><th>Symbol</th><th>Security</th><th>GICS Sector</th>"
            f"<th>GICS Sub-Industry</th></tr>{rows}</table>")
    out = parse_constituents(html, "S&P 400")
    assert len(out) == 150
    assert out[0].ticker == "T0-B" and out[0].sector == "Energy" and out[0].index == "S&P 400"
