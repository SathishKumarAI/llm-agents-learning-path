# `apps/web/api/agent_web/logs.py`

## What this file does
It writes the web API's logs as JSON lines on stdout. `RequestLog` (an ASGI middleware) writes one
`request` line for each HTTP request and sets `X-Request-ID` on each response. The request ID is
in a context variable, so the `turn` line of `sse.py` carries the same ID. It does not choose the
turn's fields (`sse.py`) or count metrics (`metrics.py`).

## Why it exists
uvicorn's access log is plain text with no user, no route template and no ID. When a user says
"my chat failed at 10:15", you need one ID that finds the request line and the turn line.

## How to think about it
The simplest log is `print()`. A JSON line is the next step: a machine can filter it (`jq`,
Loki, CloudWatch) with no regex.

```json
{"ts": "2026-12-20T05:47:19.507Z", "level": "info", "logger": "agent_web", "msg": "turn", "request_id": "55ad6dd3b5854021a5ddee8896662351", "event": "turn", "model": "anthropic:claude-sonnet-5-5", "tokens_in": 1000, "tokens_out": 200, "tool_calls": 1, "cost_usd": 0.004, "outcome": "done", "duration_ms": 12.6}
```

That line is real: the browser check of 2026-12-19 wrote it (a scripted model under a priced name).

| Field | In the `request` line | In the `turn` line |
|---|---|---|
| `request_id` | yes | yes: the same ID |
| `user` | the user name, `-` before the login | no |
| `route`, `method`, `status`, `duration_ms` | yes | `duration_ms` only |
| `model`, `tokens_in`, `tokens_out`, `tool_calls`, `cost_usd`, `outcome` | no | yes |

What a line never holds: a token, a password, a message, a tool argument or result, a file.
`test_observe.py` sends a secret question, logs in, and checks that none of these is in any line.

stdlib `logging` with a small formatter is enough. `structlog` was the other option. It is good,
but here it would add a package for about 20 lines of code.

## Block by block

### Block 1: one JSON object for each line

```python
line = {
    "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S") + f".{int(record.msecs):03d}Z",
    "level": record.levelname.lower(),
    "logger": record.name,
    "msg": record.getMessage(),
    "request_id": getattr(record, "request_id", "-"),
    **getattr(record, "fields", {}),
}
```

- **What:** a caller logs `log.info("turn", extra={"fields": {...}})`. The formatter puts those
  fields at the top level.
- **Why one `fields` key:** a caller can only add what it names. The formatter never copies the
  whole record, so no field arrives by accident.
- **Why `converter = time.gmtime`:** the `Z` says UTC. Local time in logs breaks at a time change.

### Block 2: the request ID is fixed when the line is made

```python
def _with_request_id(record: logging.LogRecord) -> bool:
    """A logger filter: it runs when the line is made, while the request's context is still
    there. A handler that formats later (a queue, pytest's caplog) still gets the right ID."""
    record.request_id = REQUEST_ID.get()
    return True
```

- **What:** a filter on the `agent_web` logger copies the ID into the record.
- **Found while testing:** the first version read the context variable in the formatter. A test
  formatted the records later, and every ID was `-`. A filter runs at `log.info()` time.

### Block 3: a client's ID, only if it is clean

```python
if sent and len(sent) <= config.REQUEST_ID_MAX_CHARS and _SAFE_ID.fullmatch(sent):
    return sent
return uuid.uuid4().hex
```

- **What:** a proxy or a client can send `X-Request-ID`, and the API keeps it. Then one ID goes
  through nginx, the API and the logs.
- **Why the check:** the header comes from outside. A newline or a fake `"user": "root"` in it
  must not reach a log line. A bad ID is replaced, not refused.

### Block 4: the request line

```python
route = getattr(scope.get("route"), "path", None) or "unmatched"
```

- **What:** the route template, like `/threads/{thread_id}/messages`, not the real path.
- **Why:** a template groups all threads. A real path in a metric label makes one time series
  for each thread, and Prometheus slows down. Starlette sets `scope["route"]` when it matches.
- **The user:** `current_user` (`auth.py`) puts the name in `request.state`. This middleware
  reads it from `scope["state"]` after the route ends.
- **Why `finally`:** a request that raises still gets its line, with status 500.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| Two lines for each request | uvicorn's access log is on | `agent-web` and the Docker image turn it off (`--no-access-log`) |
| `"request_id": "-"` in a line | The line was made outside a request (start up) | Expected |
| `"route": "unmatched"` | A path with no route (a 404) | Expected: all unknown paths share one label |
| `"user": "-"` on a route that needs a login | The request failed before `current_user` (a 401) | Expected |

## Try it
1. Run `uv run agent-web`, then `curl -H "x-request-id: my-test-1" http://127.0.0.1:8000/healthz`.
   Check: the response has `x-request-id: my-test-1`, and so does the log line.
2. Send `x-request-id` with 65 characters. Check: the response has a new 32-character ID.
