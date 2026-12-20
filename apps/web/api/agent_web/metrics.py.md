# `apps/web/api/agent_web/metrics.py`

## What this file does
`Metrics` holds the Prometheus counters and histograms of one app: requests, request time, turn
time, tokens, tool calls and cost, each by model or route. `metrics_route` is `GET /metrics`, in
Prometheus text, behind its own token.

## Why it exists
A log line answers "what happened in this request?". A metric answers "how many, how fast, how
much, over time?". With metrics, a dashboard can show tokens by model for each hour, or the slow
turns, with no log search.

## How to think about it

| Metric | Type | Labels | Answers |
|---|---|---|---|
| `agent_requests_total` | counter | `method`, `route`, `status` | How many 401, 404, 429? |
| `agent_request_seconds` | histogram | `route` | How slow is each route? |
| `agent_turn_seconds` | histogram | `model` | How long does a turn take for each model? |
| `agent_tokens_total` | counter | `model`, `direction` (`in`, `out`) | Tokens by model |
| `agent_tool_calls_total` | counter | `model` | Tool calls by model |
| `agent_cost_usd_total` | counter | `model` | Cost from `config.PRICES`; no price adds 0 |

`prometheus_client` adds `_total` to each counter name. A label value must come from a small set:
a model name or a route template, never a thread ID or a user name.

### Why `/metrics` has its own token

| Option | Why not, or why |
|---|---|
| Open, like `/healthz` | Anyone could see which models you use and how much |
| A user's JWT | A scraper is not a person. Its key must not expire in 15 minutes |
| Bind it to another port | Two servers in one process. More code for the same result |
| A bearer token from `METRICS_TOKEN` (this file) | Prometheus sends it (`authorization: credentials` in a scrape config). Empty = off |

In compose, nginx also refuses `/api/metrics`. A scraper reads `http://api:8000/metrics` inside the
compose network.

## Block by block

### Block 1: one registry for each app

```python
self.registry = CollectorRegistry()
```

- **What:** all metrics of this app register here, not in the global default registry.
- **Why:** the global registry refuses a second metric with the same name. Each test makes a new
  app; with the global registry the second app fails at start.

### Block 2: a turn's numbers

```python
self.turn_seconds.labels(model).observe(turn["duration_ms"] / 1000)
self.tokens.labels(model, "in").inc(turn["tokens_in"])
self.tokens.labels(model, "out").inc(turn["tokens_out"])
self.tool_calls.labels(model).inc(turn["tool_calls"])
self.cost.labels(model).inc(turn["cost_usd"] or 0.0)
```

- **What:** `sse.py` calls this at the end of each turn with the same dict that it logs.
- **Why `or 0.0`:** a model with no price adds nothing. The log line and the `done` event still
  say `null`, so "free" and "unknown" stay apart there.

### Block 3: the token check

```python
sent = request.headers.get("authorization", "")
if not hmac.compare_digest(sent.encode(), f"Bearer {expected}".encode()):
    raise HTTPException(401, "Send the metrics token.", headers={"WWW-Authenticate": "Bearer"})
```

- **What:** a wrong or missing token is a 401. No `METRICS_TOKEN` at all is a 404: the route is off.
- **Why `hmac.compare_digest`:** a plain `==` stops at the first wrong character. The time can
  tell an attacker how many characters are right. `compare_digest` takes the same time for all.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `GET /metrics` is 404 | `METRICS_TOKEN` is empty | Set it in `.env`, restart the API |
| `Duplicated timeseries in CollectorRegistry` | A metric in the global registry, made twice | Register on `self.registry` only |
| Prometheus is slow, many series | A label with many values (a thread ID) | Labels only from small sets: route templates, model names |

## Try it
1. Set `METRICS_TOKEN=abc` and start the API. Run
   `curl -H "authorization: Bearer abc" http://127.0.0.1:8000/metrics | grep agent_requests_total`.
   Check: one row for each route and status that you called.
