# `tests/test_costs.py`

## What this file does
Tests of the dated price table and of `agentkit.costs`. Each row has a date and a source, and no
date is in the future. A local model costs 0. An unknown model has no cost. The longest prefix wins.

## Why it exists
A price table goes stale in silence. These tests make the rules of the table hard to break: a row
with no source or no date fails CI.

## How to think about it
The test cannot check that a price is right; only a person on the provider's page can. It checks
that each row says when and where someone read it.

## Block by block

### Block 1: every row has a date and a source

```python
checked = dt.date.fromisoformat(price.checked)
assert checked <= today, f"{name}: checked in the future"
assert price.source.startswith(("https://", "local:")), f"{name}: no source"
```

- **What:** a bad date raises `ValueError`; a future date or a missing source fails.

### Block 2: no guess

```python
assert cost_usd("openai:gpt-5-mini", 10, 10) is None  # not checked: no row, no guess
```

- **What:** `openai:gpt-5-mini` was not on OpenAI's pricing page on 2026-12-19, so it has no row.

## Try it
1. Add a row with `checked="2099-01-01"`. Check: the first test fails.
