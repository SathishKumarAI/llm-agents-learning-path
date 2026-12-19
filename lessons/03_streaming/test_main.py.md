# `lessons/03_streaming/test_main.py`

## What this file does
It tests the three steps of lesson 03 with a fake model that streams word by word.

## Why it exists
The async code (`collect`, `two_users`) is easy to break: a missing `await` gives a coroutine, not
text. These tests run the async code for real with `asyncio.run`.

## How to think about it
`GenericFakeChatModel` splits its reply on spaces when it streams: `"one two three"` becomes 5
chunks (`one`, ` `, `two`, ` `, `three`). So a test can check that the chunks join back to the
full text.

## Block by block

### Block 1: a fake for each reply

```python
def fake(*texts: str) -> GenericFakeChatModel:
    return GenericFakeChatModel(messages=iter([AIMessage(content=t) for t in texts]))
```

- **What:** a fake model that gives each text in order, one per call.
- **Why one text per call:** `two_users` calls the model 2 times. The fake needs 2 replies, or
  the second call fails with `RuntimeError: generator raised StopIteration` (measured).

### Block 2: async tests with `asyncio.run`

```python
text, first = asyncio.run(lesson.collect(fake("one two three"), "q"))
assert text == "one two three"
```

- **What:** runs the async function to the end in a normal test.
- **Why not `pytest-asyncio`:** `asyncio.run` is in the standard library. One line, no plugin.

### Block 3: two users

```python
total, firsts = asyncio.run(lesson.two_users(fake("Ganga Yamuna Kaveri", "Rhine Danube Po")))
assert len(firsts) == 2
assert total >= max(firsts)
```

- **What:** both streams finish, and the total is not less than the slower first token.

## Try it

1. Give `fake(...)` only one text in the two-users test. Run it. Check: it fails, and you can say
   why.
