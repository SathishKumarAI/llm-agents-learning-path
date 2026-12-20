# Lesson 27: tracing

## Goal

At the end of this lesson, you can:

1. Record every model call, tool call and middleware step of an agent run, on your own machine.
2. Read a trace as a tree, and find where the time went.
3. Open the traces in the MLflow UI.
4. Say what tracing costs, in numbers.

## Concept

The total time of a run tells you **that** it was slow. A trace tells you **where**. Each step is a
**span**: a name, a type, a start and an end, the inputs and the outputs. Spans nest: the researcher's
tool calls are inside the lead's `browser_researcher` span.

```mermaid
flowchart TD
  R["LangGraph (the run) 35.5 s"] --> M1["ChatOllama 20.3 s  <- the problem"]
  R --> T["browser_researcher [TOOL] 14.0 s"]
  T --> M2["ChatOllama 2.2 s"]
  T --> B1["browser_open 1.8 s"]
  T --> more["..."]
  R --> M3["ChatOllama 1.2 s"]
```

| Choice | Why |
|---|---|
| MLflow tracing, local SQLite | No account, no network, open source. The traces stay on your disk |
| `mlflow.langchain.autolog()` | One line; every LangChain and LangGraph run is traced |
| Off unless `TRACING_URI` is set | A trace keeps every prompt and every page; `mlflow` takes 3.4 s to import |
| LangSmith | A good hosted choice. It needs an account and sends the traces to their servers |

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/tracing.py` | `enable_tracing(uri)`, `span_rows(trace)` |
| `main.py` | Measures the cost of tracing, then traces lesson 25's lead + researcher |
| `test_main.py`, `tests/test_tracing.py` | The span tree print; a real traced run with a scripted model |

## Run it

```bash
uv run python lessons/27_tracing/main.py ollama:qwen38-27b
uv run mlflow ui --backend-store-uri sqlite:///<the path that it prints>
```

Real run on 2026-12-19, `qwen38-27b`, right after the lesson 26 runs on `llama3.1:8b`:

```text
--- import mlflow and turn tracing on: 3.4 s ---
--- 20 fake runs: 0.10 s without tracing, 0.53 s with it ---
--- the real run: 35.5 s, tokens {'input_tokens': 7727, 'output_tokens': 603, 'total_tokens': 8330} ---
  LangGraph [CHAIN] 35,504 ms
      ChatOllama [CHAT_MODEL] 20,268 ms
      browser_researcher [TOOL] 14,044 ms
            ChatOllama [CHAT_MODEL] 2,221 ms
            browser_open [TOOL] 1,750 ms
            ...
      ChatOllama [CHAT_MODEL] 1,180 ms
```

**The trace found the problem at once.** The lead's first model call took 20.3 s; every other call
took 1 s to 2.4 s. A guess: Ollama had to load `qwen38-27b` again after the `llama3.1:8b` runs.
Test of the guess, a second run at once:

| | First run (cold) | Second run (warm) |
|---|---|---|
| Whole run | 35.5 s | 17.2 s |
| The lead's first model call | 20.3 s | 5.2 s |

About 15 s of the first run was the model load, not the agent. The total time alone could not tell
you that.

**What tracing costs:** 3.4 s to 3.5 s once, to import `mlflow`. Then about 24 ms per run
((0.56 s - 0.09 s) / 20 scripted runs). On a 17 s run, that is less than 0.2%.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `search_traces` finds nothing | Traces are written in the background | `mlflow.flush_trace_async_logging()` first |
| Tests trace each other's runs | `autolog()` is global | `mlflow.langchain.autolog(disable=True)` in a `finally` |
| `SADeprecationWarning: The noload loader strategy is deprecated` | Inside MLflow 3.18.2 | Not our code; safe to ignore |
| pyright: `"langchain" is not exported from module "mlflow"` | A lazy submodule | `import mlflow.langchain as mlflow_langchain` |
| Private data in a trace | A trace keeps every prompt and page | Keep `.db` and `mlruns/` out of git (done), and off by default |

## Exercises

1. Set `TRACING_URI=sqlite:///.agent/traces.db` in `.env`, and run lesson 26. Open the UI and find
   the refused "Buy now" click.
2. Run `ollama stop qwen38-27b`, then this lesson. Check: the first model call is slow again.
3. Give a span a tag: wrap a run in `with mlflow.start_span("my task"):`. Find it in the UI.

Next: lesson 28, evals: a dataset, a judge, and a CI gate.
