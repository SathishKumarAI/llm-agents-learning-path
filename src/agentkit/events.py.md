# `src/agentkit/events.py`

## What this file does
`turn_events(agent, request, thread_id, seen)` runs one turn (or resumes a paused one) and gives
plain events: `Text`, `ToolCall`, `ToolResult`, `Approval`, `Done`.

## Why it exists
LangGraph's stream format is the part most likely to change. Here it is in one small file; the UI
only knows five small classes. Two apps use it: the terminal agent (`apps/cli`) and the web API
(`apps/web/api`, lesson 34). So it moved from `apps/cli` into `agentkit` in lesson 34.

## How to think about it
Two stream modes at once, each for what it does best:

| Mode | Gives | We use it for |
|---|---|---|
| `messages` | each model token as it arrives | `Text`: the reply grows on screen |
| `updates` | each graph step when it ends | `ToolCall` with all its arguments, `ToolResult`, token counts |

A tool call in `messages` mode arrives in pieces (`tool_call_chunks`). In `updates` mode it arrives
whole, once.

## Block by block

```python
async for mode, data in stream:
    if mode == "messages":
        chunk, _meta = data
        if isinstance(chunk, AIMessage) and isinstance(chunk.content, str) and chunk.content:
            yield Text(chunk.content)
        continue
    ...
    for update in data.values():  # one entry for each graph node that just finished
        for message in (update or {}).get("messages", []):
```

- **`isinstance(chunk, AIMessage)`:** `messages` mode also gives the tool results. Only the model's
  text is a reply.
- **`update or {}`:** a middleware step can end with no update (`None`).
- **Measured live (qwen38-27b):** the text is not shown twice. LangGraph does not send the final
  message again when it already sent its tokens.

### The pause (lesson 30)

```python
if "__interrupt__" in data:
    yield Approval(data["__interrupt__"][0].value["action_requests"])
    continue
...
if message.id in seen:
    continue
```

- **What:** `HumanInTheLoopMiddleware` pauses the run with an `__interrupt__` update that holds the
  calls to ask about.
- **Why `seen`:** measured, on resume the middleware sends the paused `AIMessage` again. Without the
  set, the UI showed a second panel for the same call and counted its tokens twice.
- **Over HTTP (lesson 34):** the resume is a new request, so a set in memory is gone. The web API
  gives the IDs of the messages in the saved thread as `seen`.

## Try it
1. Print every `(mode, data)` for one turn with a scripted model. Count the `updates` entries.
