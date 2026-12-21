# `apps/web/api/tests/test_observe.py`

## What this file does
Tests of lesson 39. Each request gets one JSON line, with the request ID in and out. A bad ID is
replaced. A turn gets a `turn` line with numbers and the cost, and the `done` event has the cost.
A failed turn logs only the error class. `GET /metrics` needs its own token.

## Why it exists
A log that leaks a password, or a metric with the wrong count, looks fine until it hurts. These
tests read the lines and the metrics as a person would.

## How to think about it
The model is a scripted fake, but its name is `anthropic:claude-sonnet-5-5`, so the price table
gives a real cost. The last answer carries `usage_metadata` (1,000 in, 200 out), as a real model
reply does. The expected cost is 1,000 x $2 + 200 x $10 for each 1M tokens: $0.004.

`lines()` formats each captured record with the real `JsonFormatter`, so the test reads what
stdout would show.

## Block by block

### Block 1: nothing private in any line

```python
every_line = "\n".join(JsonFormatter().format(rec) for rec in caplog_info.records)
token = ada["authorization"].removeprefix("Bearer ")
for private in (SECRET_TEXT, PASSWORD, token, "6*7"):
    assert private not in every_line, private
```

- **What:** the question, the password, the JWT and the tool argument are in no log line.

### Block 2: the metrics after one turn

```python
assert f'agent_tokens_total{{direction="in",model="{SONNET}"}} 1000.0' in text
assert f'agent_tokens_total{{direction="out",model="{SONNET}"}} 200.0' in text
assert f'agent_cost_usd_total{{model="{SONNET}"}} 0.004' in text
```

- **What:** the scrape text has the same numbers as the `done` event.
- **The last check:** the thread ID is not in the scrape text: the route label is the template.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| Every `request_id` is `-` | The formatter read the context variable later | The logger filter in `logs.py` fixes the ID at log time |
| `assert 401 == 404` in the "off" check, only on your machine | Your `.env` sets `METRICS_TOKEN`, and the app read it | The test passes `metrics_token=""`. Found in the live batch, 2026-12-21 |

## Try it
1. Add `turn["text"] = str(request)` at the start of `sse_turn` in `sse.py`. Check: the privacy test fails and names the
   question.
