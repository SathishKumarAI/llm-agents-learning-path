# Lesson 07: `create_agent` and middleware

## Goal

At the end of this lesson, you can:

1. Replace the hand-written loop of lesson 06 with `create_agent`.
2. Say what middleware is, and add the prebuilt middleware that a real agent needs.
3. Write your own middleware with `@wrap_tool_call`, and know the order it runs in.
4. Stream the steps of an agent run, as a terminal UI does.

## Concept

`create_agent` is the lesson 06 loop, built as a LangGraph graph with two nodes:

```mermaid
flowchart LR
  S((start)) --> M[model node]
  M -->|tool_calls| T[tools node]
  T --> M
  M -->|no tool_calls| E((end))
```

**Middleware** is code that runs around these nodes. It is how you add policy without changing the
loop. Rule from the LangChain docs: put policy in code, not only in the prompt. A prompt asks; code
enforces.

| Hook | Runs | Example |
|---|---|---|
| `before_model`, `after_model` | before or after each model call | trim history, check the reply |
| `wrap_model_call` | around each model call | retry, fallback, change the model |
| `wrap_tool_call` | around each tool call | log, time, block, turn errors into messages |

Prebuilt middleware in LangChain 1.7.0 (each one replaces code that you would write yourself):

| Middleware | What it does | Used in |
|---|---|---|
| `ToolErrorMiddleware(on_error)` | Tool exception becomes an error `ToolMessage` | `build_agent` (now) |
| `ModelCallLimitMiddleware(run_limit=)` | Stops the run after N model calls | `build_agent` (now) |
| `ModelRetryMiddleware`, `ModelFallbackMiddleware` | Retry a failed call; use another model | step 39 (production) |
| `HumanInTheLoopMiddleware` | Ask a person before a tool runs | lesson 09 |
| `SummarizationMiddleware` | Shorten old history | lesson 10 |
| `PIIMiddleware` | Remove personal data | lesson 26 |

**Order.** Middleware in the list runs from the outside in. The first in the list wraps all the
others. `build_agent` puts its defaults first, so `ToolErrorMiddleware` is outside your own
middleware. A failed tool call reaches your middleware as an **exception**, not as a message.

## Code walk

| File | What it does |
|---|---|
| `main.py` | `city_population`, `log_tool_calls` (our middleware), and 3 steps |
| `src/agentkit/agent.py` | `build_agent()`: `create_agent` + safe defaults. Every app uses it |
| `src/agentkit/tools/calculator.py` | The calculator, moved here from lesson 06 |
| `test_main.py`, `tests/test_agent.py` | Tests with `agentkit.testing.fake_model` |

## Run it

```bash
uv run python lessons/07_create_agent/main.py
```

Output from a real run (2026-12-19, `ollama:llama3.1:8b`, `temperature=0`, IDs removed):

```text
--- Step 1: create_agent with no middleware, a tool fails ---
the whole run crashed: KeyError("unknown city 'Atlantis'; known cities: Avalon, Brightwater, Cedar Falls")
--- Step 2: build_agent (safe defaults) + our logging middleware ---
Q: What is the population of Atlantis?
  [tool] city_population({'city': 'Atlantis'}) raised KeyError
A: Atlantis is unknown.
Q: What is the population of Avalon plus Brightwater?
  [tool] city_population({'city': 'Avalon'}) -> '312450' in 0.3 ms
  [tool] city_population({'city': 'Brightwater'}) -> '48210' in 0.2 ms
  [tool] calculator({'expression': '(2 + 3) * 4'}) -> '20' in 0.3 ms
A: ... The total population is 20 * 48210 = 964200.
--- Step 3: stream the steps of one run ---
  model -> ai: [city_population(Cedar Falls), calculator('0.15 * result')]
  tools -> tool: 1204900
  tools -> tool: Error: only numbers and + - * / % ** ( ) are allowed
  model -> ai: [calculator('0.15 * 1204900')]
  tools -> tool: 180735
  model -> ai: 15% of the population of Cedar Falls is approximately 180,735.
```

What this run shows:

| Step | Result | Lesson |
|---|---|---|
| 1 | The run crashed on one tool error | `create_agent` re-raises tool exceptions by default (measured). Turn on `ToolErrorMiddleware` |
| 2, Atlantis | "Atlantis is unknown." | The error went to the model, and the system prompt rule ("say unknown") worked. Lesson 06 added mythology |
| 2, sum | **Wrong: 964200** | The model sent the docstring example `(2 + 3) * 4` to the calculator |
| 3 | Right: 180735 | The model sent a placeholder, read the error, and tried again with the real number |

### The wrong sum, measured

The same question is wrong on each run at `temperature=0`. A fix was tried and measured:

| Change | Sum question | Lesson 06 score (`llama3.1:8b`) |
|---|---|---|
| Docstring with the example (kept) | wrong: uses `(2 + 3) * 4` | 5/6 |
| Docstring with no example | wrong: invents 123456 with no lookup at all | 4/6 |
| Same question on `ollama:qwen38-27b` | **right: 360,660** | 6/6 |

The docstring was not the cause. The small model is not reliable on tasks with many steps. The
fix is a stronger model, and evals that catch the error (lesson 28). Prompt tricks for one
question do not make a model reliable.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `KeyError` (or any tool error) ends the run | `create_agent` with no `ToolErrorMiddleware` | Use `build_agent` |
| `ValueError: ToolErrorMiddleware requires on_error` | `ToolErrorMiddleware()` with no function | Pass a function, like `agentkit.agent.error_to_message` |
| Your middleware does not see failed tool calls | It catches no exception; the error middleware is outside it | `try`/`except`, then `raise` (see `log_tool_calls`) |
| `AttributeError: 'ToolMessage' object has no attribute 'tool_calls'` | Only `AIMessage` has `tool_calls` | `getattr(message, "tool_calls", None)` |
| The last message is "Model call limits exceeded" | The agent hit `MAX_MODEL_CALLS` (12) | Read the steps; raise the limit only with a reason |

## Exercises

1. Run `uv run python lessons/07_create_agent/main.py ollama:qwen38-27b`. Check: the sum is 360,660.
2. Write a middleware with `@wrap_tool_call` that refuses any `calculator` call whose expression has
   more than 50 characters. Return a `ToolMessage` with an error, and do not call `handler`.
   Check: write a test with `fake_model` first.
3. Pass `max_model_calls=2` to `build_agent` and ask the Cedar Falls question. Check: the last
   message says the limit was exceeded.

Next: lesson 08, coding tools (read, write, edit, search, shell).
