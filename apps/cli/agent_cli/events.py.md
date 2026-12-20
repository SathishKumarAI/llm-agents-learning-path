# `apps/cli/agent_cli/events.py`

## What this file does
`turn_events(agent, text, thread_id)` runs one turn and gives four plain events: `Text`, `ToolCall`,
`ToolResult`, `Done`.

## Why it exists
LangGraph's stream format is the part most likely to change. Here it is in one small file; the UI
only knows four small classes. The web app (step 34) can use the same events.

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
    for update in data.values():  # one entry for each graph node that just finished
        for message in (update or {}).get("messages", []):
```

- **`isinstance(chunk, AIMessage)`:** `messages` mode also gives the tool results. Only the model's
  text is a reply.
- **`update or {}`:** a middleware step can end with no update (`None`).
- **Measured live (qwen38-27b):** the text is not shown twice. LangGraph does not send the final
  message again when it already sent its tokens.

## Try it
1. Print every `(mode, data)` for one turn with a scripted model. Count the `updates` entries.
