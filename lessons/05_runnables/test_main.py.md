# `lessons/05_runnables/test_main.py`

## What this file does
It tests the chain, the batch order, the parallel branches and the fallback, with fake models.

## Why it exists
A fallback is code that runs only when something breaks. In normal use it never runs, so a bug in
it stays hidden until the worst moment. A test makes it run on purpose.

## How to think about it
To test a failure path, make a part that always fails. Here `broken` is a function that raises.
`RunnableLambda(broken)` is a Runnable that always fails.

## Block by block

### Block 1: a part that always fails

```python
def broken(_):
    raise ConnectionError("model server is down")
```

- **What:** the smallest "model server is down".

### Block 2: batch order

```python
chain = lesson.feeling_chain(fake("A", "B", "C"))
# max_concurrency=1 so the fake's replies come back in a known order.
out = chain.batch([{"text": "1"}, {"text": "2"}, {"text": "3"}], config={"max_concurrency": 1})
assert out == ["A", "B", "C"]
```

- **What:** the outputs are in the same order as the inputs.
- **Why `max_concurrency=1`:** the fake gives its replies in call order. With many threads, the call
  order can change, and the test would fail for a reason that is not a bug.

### Block 3: the fallback

```python
chain = lesson.with_backup(RunnableLambda(broken), fake("Hello there"))
assert chain.invoke("hi").content == "Hello there"
```

- **What:** the primary raises, the backup answers.

### Block 4: both fail

```python
chain = lesson.with_backup(RunnableLambda(broken), RunnableLambda(broken))
with pytest.raises(ConnectionError):
    chain.invoke("hi")
```

- **What:** when all fail, the error comes out. It is not hidden.

## Try it

1. In `main.py`, change `with_fallbacks([backup])` to `with_fallbacks([])`. Run the tests.
   Check: the fallback test fails with `ConnectionError`.
