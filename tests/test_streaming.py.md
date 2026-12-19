# `tests/test_streaming.py`

## What this file does
It tests `agentkit.streaming.stream_reply`: the chunk order, the full message, and the timings.

## Why it exists
The terminal agent depends on this loop. If the order breaks, the user sees scrambled text. If the
sum breaks, the token counts are wrong.

## How to think about it
Test each promise in the docstring of `stream_reply` one time: "calls `on_text` for each chunk",
"returns the full message", "returns the timings".

## Block by block

### Block 1: order

```python
seen: list[str] = []
stream_reply(fake("one two three"), "x", on_text=seen.append)
assert seen == ["one", " ", "two", " ", "three"]
```

- **What:** `seen.append` is the `on_text` function. The list records each call in order.
- **How to think:** a list method is the smallest fake for "a function that was called".

### Block 2: full message

```python
result = stream_reply(fake("one two three"), "x", on_text=lambda _: None)
assert result.message.content == "one two three"
```

### Block 3: timings

```python
result = stream_reply(fake("a b"), "x", on_text=lambda _: None)
assert 0 <= result.first_token_s <= result.total_s
```

- **What:** the first token cannot come after the end.
- **Why not an exact time:** time depends on the machine. Test the relation, not the number.

## Try it

1. In `streaming.py`, change `full + chunk` to `chunk`. Run `uv run pytest tests/test_streaming.py`.
   Check: the full-message test fails. Then change it back.
