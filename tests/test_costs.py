"""The dated price table (config.PRICES) and agentkit.costs: no guessed price, ever.

Owns: the rules of the table (a date, a source, no future date) and cost_usd().
Does not own: where a cost is shown (the CLI's /cost, the web app's done event).
"""

import datetime as dt

from agentkit import config
from agentkit.costs import cost_usd, price_of


def test_every_price_has_a_checked_date_and_an_official_source():
    today = dt.date.today()
    for name, price in config.PRICES.items():
        checked = dt.date.fromisoformat(price.checked)
        assert checked <= today, f"{name}: checked in the future"
        assert price.source.startswith(("https://", "local:")), f"{name}: no source"
        if name.startswith("anthropic:"):
            assert price.source.startswith("https://platform.claude.com/"), name
        assert price.per_in >= 0 and price.per_out >= 0


def test_a_local_model_costs_0_and_an_unknown_model_has_no_cost():
    assert cost_usd("ollama:llama3.1:8b", 5000, 5000) == 0.0
    assert cost_usd("openai:gpt-5-mini", 10, 10) is None  # not checked: no row, no guess
    assert cost_usd("anthropic:claude-x", 10, 10) is None


def test_the_cost_is_per_million_tokens_in_and_out():
    assert cost_usd("anthropic:claude-sonnet-5-5", 1_000_000, 0) == 2.0
    assert cost_usd("anthropic:claude-sonnet-5-5", 0, 1_000_000) == 10.0
    assert cost_usd("anthropic:claude-opus-5-5", 1000, 200) == 0.008


def test_the_longest_prefix_wins(monkeypatch):
    rows = {
        "x:": config.Price(1.0, 1.0, "2026-12-19", "local: test"),
        "x:big": config.Price(9.0, 9.0, "2026-12-19", "local: test"),
    }
    monkeypatch.setattr(config, "PRICES", rows)
    assert price_of("x:big-2") == rows["x:big"]
    assert price_of("x:small") == rows["x:"]
