# `src/agentkit/streaming.py`

## What this file does
`stream_reply()` streams a model reply, gives each text chunk to a function you pass, and
returns the full message and two timings.

## Why it exists
The terminal agent (step 29) prints text as it arrives, and shows the timings. Each caller would
write the same loop. One function, one loop, one test file.

## How to think about it
The function does not print. It calls `on_text`. The caller decides what "show" means: `print` in a
lesson, a widget update in the Textual app, a list in a test. This keeps the loop the same in all
three places.

## Block by block

### Block 1: the result

```python
@dataclass
class StreamResult:
    message: AIMessageChunk  # all chunks added together: full text, token counts, tool calls
    first_token_s: float  # time to first token: what the user feels as "speed"
    total_s: float
```

- **What:** the three things a caller needs after a stream.
- **Why a dataclass and not a tuple:** `result.first_token_s` reads clearly. `result[1]` does not.

### Block 2: the loop

```python
for chunk in model.stream(messages):
    if first is None:
        first = time.perf_counter() - start
    full = chunk if full is None else full + chunk
    if isinstance(chunk.content, str) and chunk.content:
        on_text(chunk.content)
```

- **What:** for each chunk, note the first time, add the chunk to the total, and pass the text on.
- **Why `full + chunk`:** `AIMessageChunk` defines `+`. It joins text, adds token counts, and joins
  tool call pieces. Without the sum, the token counts in the last chunk would be the only ones.
- **Why the `isinstance(..., str)` check:** some providers send content as a list of parts (text,
  tool call). This lesson shows only plain text. Lesson 06 handles tool calls.
- **Why skip empty chunks:** some chunks carry only metadata (the token counts at the end). There is
  no text to show.

### Block 3: the empty case

```python
return StreamResult(full or AIMessageChunk(content=""), first or total, total)
```

- **What:** if the model sends no chunk, return an empty message, and the total time as the first
  time.
- **Why:** the caller can always read `result.message.content`. It never gets `None`.

## Try it

1. Call `stream_reply(get_model(), "Hi", on_text=lambda t: None)` and print
   `result.message.usage_metadata`. Check: it has `input_tokens` and `output_tokens`.
