# Lesson 05: runnables, batch, parallel and fallbacks

## Goal

At the end of this lesson, you can:

1. Say what a Runnable is, and why prompts, models and parsers share one interface.
2. Join parts into a chain with `|`.
3. Run many inputs with `batch`, and two branches at once with `RunnableParallel`.
4. Keep working when a model fails, with `with_fallbacks`.

## Concept

In LangChain, each part is a **Runnable**. Each Runnable has the same methods:

| Method | What it does |
|---|---|
| `invoke(x)` | One input, one output |
| `batch([x1, x2, ...])` | Many inputs, many outputs, in the same order, run at the same time |
| `stream(x)` | One input, the output in pieces (lesson 03) |
| `ainvoke`, `abatch`, `astream` | The async forms |

`a | b` makes a new Runnable: the output of `a` is the input of `b`. So a chain also has `invoke`,
`batch` and `stream`. That is the reason for the interface: you build big parts from small ones,
and the big part works the same way as the small one.

```mermaid
flowchart LR
  I["{'text': ...}"] --> P[ChatPromptTemplate] -->|messages| M[chat model] -->|AIMessage| S[StrOutputParser] --> O["'Elated'"]
  I --> L["RunnableLambda(count_words)"] --> W[3]
  O --> D["RunnableParallel: {'feeling': 'Elated', 'words': 3}"]
  W --> D
```

**Fallbacks.** `primary.with_fallbacks([backup])` runs `backup` with the same input if `primary`
raises. Use it when a provider is down, a model is missing, or a rate limit is hit. Agents
(lesson 07) use the same idea through `ModelFallbackMiddleware`.

## Code walk

| File | What it does |
|---|---|
| `main.py` | `feeling_chain`, `analyse` (parallel), `with_backup` (fallback), and 4 steps |
| `main.py.md` | Block by block explanation |
| `test_main.py` | Tests each part with fake models and a function that always fails |

## Run it

```bash
uv run python lessons/05_runnables/main.py
```

Output from a real run (2026-12-19, `ollama:llama3.1:8b`, `temperature=0`):

```text
--- Step 1: a chain is a Runnable ---
Elated | input variables: ['text']
--- Step 2: batch against one by one (16 inputs, after a warm-up batch) ---
['Elated', 'Frustration', 'Serene', 'Frustration'] | one by one 0.62 s, batch 0.54 s
--- Step 3: two branches in parallel ---
{'feeling': 'Serene', 'words': 3}
--- Step 4: fallback from a missing model to a working one ---
'Hello there' | 2.09 s
```

### What the batch numbers mean

Measured while the lesson was built (same process, warm model):

| Run | Batch | One by one |
|---|---|---|
| 4 inputs, first batch in the process | 2.22 s | 0.17 s |
| 4 inputs, second time | 0.15 s | 0.15 s |
| 16 inputs | 0.55 s | 0.63 s |

1. The first batch in a process costs about 2 s more, one time. Its cause was not measured. So
   the lesson does a warm-up batch first (the same rule as lesson 03).
2. On one local GPU, batch is only 13% faster for 16 inputs. The GPU does the work, and it is
   already busy. With a paid API, each request waits mostly on the network, so `batch` with
   `max_concurrency=4` can be close to 4 times faster. Measure it with your own key.

### What the fallback numbers mean

The first fallback call took 2.09 s. A second call in the same process took 0.05 s. The missing
model fails fast with `ResponseError: model 'no-such-model' not found (status code: 404)`, then
the backup answers.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `KeyError` from the prompt | The input dict has no `text` key | Check `FEELING.input_variables` |
| A fallback never runs | The primary did not raise; it returned a bad answer | Fallbacks catch exceptions only. Use a validator (lesson 04) for bad answers |
| `batch` is not faster | The server does one request at a time, or it is the first batch | Warm up first; check the server's parallel limit |
| Rate limit errors in `batch` | Too many requests at once to a paid API | Lower `max_concurrency` |

## Exercises

1. Add a third branch to `analyse`: `RunnableLambda(lambda x: x["text"].upper())`. Check: the
   result dict has 3 keys.
2. Change `max_concurrency` to 1 in Step 2. Check: batch is now as slow as one by one.
3. In Step 4, change the backup to `get_model("ollama:also-missing")`. Check: you get
   `ResponseError: model 'no-such-model' not found`. When all fail, LangChain raises the error of
   the **first** model, not the last (measured). Your logs must say that the backup failed too.

Next: lesson 06, tools and the agent loop by hand.
