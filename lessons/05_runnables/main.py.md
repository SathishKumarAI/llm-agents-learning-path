# `lessons/05_runnables/main.py`

## What this file does
It builds one chain (prompt, model, parser), then runs it 4 ways: once, as a batch, as one branch
of a parallel step, and behind a fallback.

## Why it exists
Each later part of the course is a Runnable: an agent, a retriever, a tool. If you know the one
interface, you can test, batch, stream and protect any of them in the same way.

## How to think about it
A Runnable is a function with extra methods. `invoke` is the function. `batch`, `stream` and
`with_fallbacks` come free. So write each part as a small Runnable, then join them with `|`.

## Block by block

### Block 1: the chain

```python
def feeling_chain(model: BaseChatModel) -> Runnable:
    """prompt | model | parser. Each part is a Runnable, so the whole chain is one too."""
    return FEELING | model | StrOutputParser()
```

- **What:** a dict goes in, a plain string comes out.
- **Why `StrOutputParser`:** the model returns an `AIMessage`. Most code wants only the text.
  The parser takes `.content`.
- **Why the model is an argument:** a test gives a fake, `main` gives a real model.

### Block 2: a Python function as a Runnable

```python
def count_words(inputs: dict) -> int:
    return len(inputs["text"].split())
```

- **What:** a plain function. `RunnableLambda(count_words)` makes it a Runnable.
- **Why a named function and not a `lambda`:** the type checker could not see the type of `x` in
  the lambda, and gave an error. A named function has types and a name in traces (lesson 27).

### Block 3: parallel branches

```python
def analyse(model: BaseChatModel) -> Runnable:
    """Two branches on the same input, at the same time. The result is a dict of both."""
    return RunnableParallel(
        feeling=feeling_chain(model),
        words=RunnableLambda(count_words),
    )
```

- **What:** each branch gets the same input dict. The output is `{"feeling": ..., "words": ...}`.
- **How to think:** use parallel when two jobs need the same input and not each other's output.

### Block 4: fallback

```python
def with_backup(primary: Runnable, backup: Runnable) -> Runnable:
    """If primary raises, run backup with the same input."""
    return primary.with_fallbacks([backup])
```

- **What:** if `primary` raises an exception, `backup` runs.
- **Why a function for one line:** the name says the intent in `main`, and the tests can call it.
  It is not in `agentkit`: one line is not worth a module, and agents use `ModelFallbackMiddleware`.
- **What it does not do:** a wrong answer is not an exception. A fallback does not see it.

### Block 5: the timings

```python
chain.batch(INPUTS, config={"max_concurrency": 4})  # warm-up: the first batch is slow
out, seq = timed(lambda: [chain.invoke(x) for x in many])
_, par = timed(lambda: chain.batch(many, config={"max_concurrency": 4}))
```

- **What:** one warm-up batch, then 16 inputs one by one, then 16 as a batch.
- **Why `max_concurrency`:** with no limit, `batch` sends all inputs at once. A paid API can refuse
  that with a rate limit error.

## Try it

1. Replace `StrOutputParser()` with nothing (`FEELING | model`). Run Step 1. Check: it prints an
   `AIMessage`, not a string.
