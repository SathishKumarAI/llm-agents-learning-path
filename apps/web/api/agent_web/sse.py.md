# `apps/web/api/agent_web/sse.py`

## What this file does
It turns each `agentkit.events` event into a server-sent event. It turns an exception into an
`error` event.

## Why it exists
The CLI and the web API share `turn_events`. Only the last step is different: widgets in the
terminal, SSE lines on the web. This file is that last step for the web.

## How to think about it
A server-sent event is plain text: an `event:` line, a `data:` line, then an empty line.

```text
event: tool_call
data: {"type": "tool_call", "id": "c1", "name": "calculator", "args": {"expression": "6*7"}}
```

| agentkit event | SSE `event` | data fields |
|---|---|---|
| `Text` | `text` | `text` |
| `ToolCall` | `tool_call` | `id`, `name`, `args` |
| `ToolResult` | `tool_result` | `id`, `content`, `error` |
| `Approval` | `approval` | `requests` (name, args, description) |
| `Done` | `done` | `input_tokens`, `output_tokens` |
| an exception | `error` | `message` |

## Block by block

### Block 1: one event

```python
kind = EVENT_TYPES[type(event)]
return ServerSentEvent(event=kind, data={"type": kind, **asdict(event)})
```

- **What:** FastAPI's own `ServerSentEvent` writes the lines. `asdict` gives the fields.
- **Why the type twice:** the browser's `EventSource` sends only GET. A POST stream is read with
  `fetch`, and some clients read only the `data:` lines.
- **Why `fastapi.sse` and not `sse-starlette`:** FastAPI 0.168 has it built in. No extra package.

### Block 2: the error event

```python
try:
    async for event in turn_events(agent, request, thread_id, seen):
        yield to_sse(event)
except Exception as error:  # the 200 is already sent: the client can only get an event now
    yield ServerSentEvent(event="error", data={"type": "error", "message": str(error)})
```

- **What:** a model or network error ends the stream with one `error` event.
- **Why:** the status line and headers go out before the first event. A late exception cannot be
  a 500. Without this block, the client sees a cut stream and no reason.
- **Measured (2026-12-19):** with `LLM_MODEL=ollama:no-such-model`, the stream was one event:
  `{"type": "error", "message": "model 'no-such-model' not found (status code: 404)"}`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `KeyError` on a new event class | `agentkit.events` got a new class | Add it to `EVENT_TYPES` |
| The browser shows nothing until the end | A proxy buffers the response | Turn off buffering in the proxy for `text/event-stream` |

## Try it
1. Add an `id` to each event (a counter). Check: the `id:` lines show in the `curl -N` output.
