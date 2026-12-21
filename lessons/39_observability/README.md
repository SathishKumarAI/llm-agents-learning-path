# Lesson 39: observability: logs, metrics and cost

## Goal

At the end of this lesson, you can:

1. Write JSON logs with stdlib `logging`: one line for each request, one line for each agent turn.
2. Follow one request through the logs with an `X-Request-ID`.
3. Keep tokens, passwords and message text out of every log line, and test that.
4. Count requests, turn time, tokens and cost by model with Prometheus, behind a token.
5. Give each turn a cost from a dated price table, and say "no price" instead of a guess.

## Concept

A log line tells what happened in one request. A metric tells how many and how fast, over time.
A cost turns tokens into money. All three come from the same numbers at the end of a turn.

```mermaid
flowchart LR
  B[browser] -->|X-Request-ID optional| RL[RequestLog middleware]
  RL --> R[route + sse_turn]
  R -->|done event: tokens, model, cost_usd| B
  R -->|"turn" line: model, tokens, tool calls, cost, outcome| L[(stdout JSON lines)]
  RL -->|"request" line: route, status, user, duration| L
  R -->|turn_done| M[Metrics registry]
  RL -->|request_done| M
  P[Prometheus scraper] -->|Bearer METRICS_TOKEN| E[GET /metrics]
  E --> M
  T[config.PRICES: price, checked date, source URL] --> R
```

| Question | Where to look |
|---|---|
| Why did this one chat fail? | The log lines with its `request_id` |
| How many 429 today? | `agent_requests_total{status="429"}` |
| Which model is slow? | `agent_turn_seconds` by `model` |
| How much did we spend? | `agent_cost_usd_total` by `model` (from the price table, not the bill) |

### What each choice gives you

| Choice | The other way | Why this one |
|---|---|---|
| stdlib `logging` + a JSON formatter | `structlog` | About 20 lines of code; no new package |
| A route template as the label | The real path | One series for each route, not one for each thread |
| `X-Request-ID` from the client if clean | Always a new ID | A proxy's ID then joins its logs and ours. A bad ID is replaced |
| `/metrics` with its own bearer token, off by default | Open, or a user's JWT | Usage is private; a scraper is not a person |
| `nginx` refuses `/api/metrics` | Only the token | Two walls: the browser port never shows metrics |
| `cost_usd: null` for a model with no price | 0, or a guess | "Unknown" must look different from "free" |
| A `checked` date and a URL for each price | A bare number | A reader sees when the price may be stale and where to check |

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/config.py` | `Price` and the dated `PRICES` table; `LOG_LEVEL`, `METRICS_TOKEN`, the request ID rules, the histogram buckets |
| `src/agentkit/costs.py` | `price_of()` (the longest prefix wins) and `cost_usd()` (`None` with no price) |
| `apps/web/api/agent_web/logs.py` | `JsonFormatter`, the request ID context variable and filter, `RequestLog` |
| `apps/web/api/agent_web/metrics.py` | One registry for each app, six metrics, `GET /metrics` with `hmac.compare_digest` |
| `apps/web/api/agent_web/sse.py` | The `done` event gets `model` and `cost_usd`; one `turn` line for each turn |
| `apps/web/api/agent_web/app.py` | Wires the middleware and the route; `enable_tracing()` at start; no uvicorn access log |
| `apps/web/api/agent_web/checks.py`, `auth.py` | `Picked` (the model name with its agent); the user name for the request line |
| `apps/cli/agent_cli/commands.py` | `/cost` now uses `agentkit.costs` |
| `apps/web/ui/src/chat.ts`, `components/MessageList.tsx` | A `usage` item: "1,000 tokens in, 200 out, $0.0040" under the answer |
| `docker/nginx.conf`, `docker/api.Dockerfile` | `/api/metrics` is a 404 from the page port; `--no-access-log` |
| `apps/web/api/tests/test_observe.py` | 6 tests: request line and ID, clean ID, turn line, no private data, cost, metrics |
| `tests/test_costs.py` | 4 tests: a date and a source for each row, no guess, the math, the longest prefix |

### The price table, 2026-12-19

| Row | In, out (USD for each 1M tokens) | Checked | Source |
|---|---|---|---|
| `ollama:` | 0, 0 | 2026-12-19 | local: Ollama runs on your own machine |
| `anthropic:claude-opus-5-5` | 4, 20 | 2026-12-19 | https://platform.claude.com/docs/en/about-claude/pricing |
| `anthropic:claude-sonnet-5-5` | 2, 10 | 2026-12-19 | https://platform.claude.com/docs/en/about-claude/pricing |

Not added: `claude-haiku-5-5` has two prices by prompt length, and one row would be wrong for long
prompts. `openai:gpt-5-mini` is the example in `.env.example`. It was not on OpenAI's API pricing
page (https://developers.openai.com/api/docs/pricing) on 2026-12-19. So it has no row, and the
page shows "no price for this model".

## Run it

```bash
echo "METRICS_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')" >> .env
uv run agent-web --port 8000          # JSON lines on stdout
curl -i -H "x-request-id: my-test-1" http://127.0.0.1:8000/healthz
curl -s -H "authorization: Bearer <your METRICS_TOKEN>" http://127.0.0.1:8000/metrics | grep agent_
uv run agent-web 2>&1 | jq 'select(.event == "turn")'   # only the turn lines
```

With `TRACING_URI=sqlite:///.agent/traces.db` in `.env`, each run also goes to MLflow (lesson 27).

### The checks that ran, 2026-12-19

Windows 11. No model was called: the browser check used the real API with a scripted model
under the name `anthropic:claude-sonnet-5-5`, so the price table gave a real cost.

| Check | Result |
|---|---|
| `uv run pytest apps/web/api/tests/test_observe.py tests/test_costs.py` | 10 passed |
| Chromium: log in, ask "What is 6*7?" | under the answer: `1,000 tokens in, 200 out, $0.0040`, colour `rgb(127, 132, 156)` |
| Chromium: `x-request-id` on `/api/` responses | 9 of 9 responses had a 32-character ID |
| `GET /metrics` with no token | 401 |
| `GET /metrics` with the token, after that one turn | `agent_tokens_total{direction="in",model="anthropic:claude-sonnet-5-5"} 1000.0`, `out` 200.0, `agent_tool_calls_total` 1.0 |
| The API's stdout | one JSON line for each request; the turn line and its request line had the same `request_id` |
| Mutation: put the question in the turn line | the privacy test fails: `AssertionError: my private question about cookies` |

### The live run, 2026-12-21

The two real turns of lesson 37's live run, in the lesson 38 containers.

| Check | Result |
|---|---|
| Cost line, `llama3.1:8b` | `856 tokens in, 22 out, $0.0000` |
| Cost line, `qwen38-27b` | `913 tokens in, 57 out, $0.0000` |
| `/metrics` with no token, with the token | 401, 200 |
| `/api/metrics` through nginx | 404 |
| `agent_turn_seconds_sum` | `llama3.1:8b` 8.77, `qwen38-27b` 16.4485 |
| `agent_tokens_total` in, out | `llama3.1:8b` 856, 22; `qwen38-27b` 913, 57 |
| `agent_cost_usd_total` | 0.0 for each model |
| The turn lines in `docker compose logs api` | model, tokens, tool calls, cost, outcome, `duration_ms`, `request_id`. No question or answer text |

## What can go wrong

| Symptom (as seen) | Cause | Fix |
|---|---|---|
| Every `request_id` in a test was `-` | The formatter read the context variable when the test formatted the record, after the request | A logger filter copies the ID into the record at `log.info()` time |
| `Argument of type "str \| None" cannot be assigned to parameter "name" of type "str"` (pyright) | `name or models[0]` with an untyped `models` | Type it: `models: list[str] = request.app.state.models` |
| Two access lines for each request | uvicorn's own access log is on | `access_log=False` in `agent-web`; `--no-access-log` in the image |
| `GET /metrics` is 404 | `METRICS_TOKEN` is empty: the route is off | Set it in `.env` |
| The cost is not the bill | Cache reads, batch, long context and US-only inference change the price | Use the provider's usage page for the bill |
| The cost lines are gone after a reload | The history has no usage | The totals are in `/metrics` |

## Exercises

1. Add a `agent_turns_total{model, outcome}` counter. Check: after a rejected write, the scrape
   shows `outcome="approval"` once and `outcome="done"` once.
2. Add a Prometheus service to `compose.yaml` that scrapes `http://api:8000/metrics` with the
   token. Check: in its web page, `agent_requests_total` grows when you use the chat.
3. Add a price for one more model from its provider's official page, with today's date and the
   URL. Check: `tests/test_costs.py` passes, and the cost line shows a number, not "no price".
