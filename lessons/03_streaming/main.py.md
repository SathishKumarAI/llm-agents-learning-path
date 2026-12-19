# `lessons/03_streaming/main.py`

## What this file does
It asks the same question with `invoke` and with `stream`, and prints the timings. Then it runs two
async streams at the same time.

## Why it exists
"Streaming is faster" is only half true. The total time is the same. This file measures what
changes (the time to the first token) so that you see it with your own numbers.

## How to think about it
A stream is a loop over chunks. Each chunk is a small `AIMessageChunk`. You do three things in the
loop: note the time of the first chunk, show the text, and add the chunk to a running total.
`invoke` is the same loop, done for you, with only the total returned.

## Block by block

### Block 1: wait for all

```python
def wait_for_all(model: BaseChatModel, question: str) -> tuple[str, float]:
    """Step 1: invoke. The user sees nothing until the whole reply is done."""
    start = time.perf_counter()
    reply = model.invoke(question)
    return str(reply.content), time.perf_counter() - start
```

- **What:** the baseline. One call, one reply, one time.
- **Why `perf_counter` and not `time.time`:** `perf_counter` is made for short intervals. It never
  jumps if the system clock changes.

### Block 2: one async stream

```python
async def collect(model: BaseChatModel, question: str) -> tuple[str, float]:
    """Read one async stream to the end. Return the text and the time to the first chunk."""
    start = time.perf_counter()
    first: float | None = None
    parts: list[str] = []
    async for chunk in model.astream(question):
        first = first if first is not None else time.perf_counter() - start
        parts.append(str(chunk.content))
    return "".join(parts), first or 0.0
```

- **What:** the async form of the stream loop.
- **Why `async for`:** while this loop waits for the next chunk, Python can run another loop.
  That is how one server process serves many users.
- **Why `first is not None` and not `first or ...`:** a first token time can be very small, but a
  check on `None` is exact. `first or x` would treat `0.0` as "not set".

### Block 3: two users at once

```python
async def two_users(model: BaseChatModel) -> tuple[float, list[float]]:
    """Step 3: two streams at the same time on one event loop, as a web server does."""
    start = time.perf_counter()
    results = await asyncio.gather(
        collect(model, "Name 3 rivers in India."), collect(model, "Name 3 rivers in Europe.")
    )
    return time.perf_counter() - start, [first for _, first in results]
```

- **What:** `asyncio.gather` starts both streams and waits for both.
- **How to think:** async lets your code wait for many things at once. It does not make the model
  server faster. The first-token time of the second user tells you if the server shares its work.

### Block 4: the warm-up

```python
model.invoke("Say ok.")  # warm-up: the first call in a process is slow, so do not time it
```

- **What:** one call that is not timed.
- **Why:** the first version had no warm-up, and Step 1 was 2.2 s slower than it should be.
  A test with 3 calls showed that only the first call was slow, for any question. See the README.
- **How to think:** each timing has hidden one-time costs: a model load, a connection, an import.
  Remove them before you compare.

### Block 5: print as it arrives

```python
result = stream_reply(model, QUESTION, on_text=lambda t: print(t, end="", flush=True))
```

- **What:** uses `agentkit.streaming.stream_reply` with a function that prints each chunk.
- **Why `end=""`:** a chunk is part of a line. `print` adds a new line by default.
- **Why `flush=True`:** Python can hold output in a buffer. `flush` sends it to the screen now.

## Try it

1. Change `on_text` to `lambda t: print(repr(t))`. Check: you see each chunk on its own line, and
   most chunks are one word or less.
