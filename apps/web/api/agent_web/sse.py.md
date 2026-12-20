# `apps/web/api/agent_web/sse.py`

## What this file does
It turns each `agentkit.events` event into a server-sent event. It turns an exception into an
`error` event. It adds the model and the cost to the `done` event, and writes one `turn` log line
(lesson 39). After a tool result, it adds a `screenshot` event when the browser did something
new (lesson 36). The screenshot itself comes from `live.py`.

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
| `Done` | `done` | `input_tokens`, `output_tokens`, `model`, `cost_usd` (lesson 39; `null` if no price) |
| an exception | `error` | `message` |
| a new browser action (lesson 36) | `screenshot` | `url`, `data` (a base64 JPEG) |

## Block by block

### Block 1: one event

```python
kind = EVENT_TYPES[type(event)]
return ServerSentEvent(event=kind, data={"type": kind, **asdict(event), **(extra or {})})
```

- **What:** FastAPI's own `ServerSentEvent` writes the lines. `asdict` gives the fields.
- **Why the type twice:** the browser's `EventSource` sends only GET. A POST stream is read with
  `fetch`, and some clients read only the `data:` lines.
- **Why `fastapi.sse` and not `sse-starlette`:** FastAPI 0.168 has it built in. No extra package.

### Block 2: the error event

```python
            yield to_sse(event)
            if live is not None and isinstance(event, ToolResult):
                frame = await live.frame()
                if frame is not None:
                    yield ServerSentEvent(event="screenshot", data=frame)
    except Exception as error:  # the 200 is already sent: the client can only get an event now
        turn["outcome"] = "error"
        turn["error"] = type(error).__name__  # the class only: the text can hold user data
        yield ServerSentEvent(event="error", data={"type": "error", "message": str(error)})
```

- **What:** a model or network error ends the stream with one `error` event.
- **Why:** the status line and headers go out before the first event. A late exception cannot be
  a 500. Without this block, the client sees a cut stream and no reason.
- **Measured (2026-12-19):** with `LLM_MODEL=ollama:no-such-model`, the stream was one event:
  `{"type": "error", "message": "model 'no-such-model' not found (status code: 404)"}`.

- **The frame (lesson 36):** after each tool result, `live.frame()` gives a frame only if the
  browser's action count went up. So a calculator call or a snapshot gives none. A resume after
  an approved click gives one, though the click's `tool_call` was in the first request.
- **Why not one frame for each `browser_*` result:** `ToolResult` has only the call ID. On a
  resume, the name of the paused call is not in this stream. The count needs no name.

### Block 3: the turn's numbers (lesson 39)

```python
if isinstance(event, Done):
    cost = cost_usd(model, event.input_tokens, event.output_tokens)
    turn |= {"tokens_in": event.input_tokens, "tokens_out": event.output_tokens}
    turn["cost_usd"] = cost
    yield to_sse(event, {"model": model, "cost_usd": cost})
    continue
```

- **What:** the `done` event gets the model name and the cost from `config.PRICES`. The page
  shows them under the answer.
- **Why here and not in `agentkit.events`:** the CLI has its own `/cost`. The price is a web
  concern on top of the shared event.

```python
finally:
    turn["duration_ms"] = round((time.perf_counter() - start) * 1000, 1)
    log.info("turn", extra={"fields": turn})  # numbers only: no message text, no tool args
    if on_turn is not None:
        on_turn(turn)
```

- **What:** one `turn` line for each turn, also after an error or a Stop. `on_turn` gives the
  same numbers to the metrics (`metrics.py`).
- **Why numbers only:** a log goes to more places than the database: a terminal, a log service,
  a bug report. The question, the answer and the tool arguments stay out of it.
- **The outcome:** `done`, `approval` (the turn paused), `error`, or `stopped` (the client went
  away; Python raises `GeneratorExit` or a cancel at the `yield`).

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `KeyError` on a new event class | `agentkit.events` got a new class | Add it to `EVENT_TYPES` |
| No `screenshot` event after a browser call | The call failed before an action (a refused site) | Expected: there is no new page to show |
| The browser shows nothing until the end | A proxy buffers the response | Turn off buffering in the proxy for `text/event-stream` |

## Try it
1. Add an `id` to each event (a counter). Check: the `id:` lines show in the `curl -N` output.
