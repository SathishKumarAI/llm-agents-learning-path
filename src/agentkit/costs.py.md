# `src/agentkit/costs.py`

## What this file does
`price_of(model)` finds the row of `config.PRICES` for a model name. `cost_usd(model, in, out)`
gives the USD for those tokens, or `None` when the model has no checked price.

## Why it exists
The CLI's `/cost` (lesson 31) and the web app's `done` event (lesson 39) both need a cost. One
function gives the same number to both.

## How to think about it
The cost is `tokens_in * per_in + tokens_out * per_out`, divided by 1,000,000, because the table
is in USD for each 1M tokens. The only hard part is "no price". `None` is not 0: 0 means free (a
local model), `None` means "we do not know". A guess would look like a fact.

## Block by block

### Block 1: the longest prefix wins

```python
rows = [prefix for prefix in config.PRICES if model_name.startswith(prefix)]
return config.PRICES[max(rows, key=len)] if rows else None
```

- **What:** `ollama:` matches every Ollama model. A longer row, like one model's name, beats a
  shorter one.
- **Why not the first match:** a dict keeps its order, but an edit can move a row. The longest
  match gives the same answer in any order. `tests/test_costs.py` checks it.

### Block 2: the cost

```python
price = price_of(model_name)
if price is None:
    return None
return (tokens_in * price.per_in + tokens_out * price.per_out) / 1_000_000
```

- **Example:** `anthropic:claude-sonnet-5-5`, 1,000 in, 200 out: 1,000 x 2 + 200 x 10 = 4,000;
  divided by 1,000,000 is $0.004.
- **What it does not count:** cache reads, batch discounts, data residency. The table has the base
  price only, so this is an estimate, not the bill.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| "no price for this model" | No row in `config.PRICES` | Read the price on the provider's page, add a row with today's date and the URL |
| The cost is lower than the bill | Cache writes or long context cost more | Use the provider's usage page for the bill |

## Try it
1. Run `uv run python -c "from agentkit.costs import cost_usd; print(cost_usd('anthropic:claude-opus-5-5', 1000, 200))"`.
   Check: `0.008`.
