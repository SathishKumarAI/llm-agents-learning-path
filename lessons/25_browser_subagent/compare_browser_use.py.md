# `lessons/25_browser_subagent/compare_browser_use.py`

## What this file does
It runs the lesson's task with Browser Use 1.0.12 and the same local model, and prints the time,
the steps, and the same score.

## Why it exists
The plan promised a comparison with a ready-made browser agent. Browser Use is the most used one in
Python.

## How to think about it
Browser Use is not a dependency of this repo. `uv run --with browser-use==1.0.12` adds it for one
run, in a separate environment, and our `uv.lock` does not change.

## Block by block

### Block 1: a local model through the OpenAI API

```python
# Ollama also speaks the OpenAI API at /v1, so Browser Use's OpenAI class can use it.
llm = ChatOpenAI(model=MODEL, base_url=f"{config.OLLAMA_BASE_URL}/v1", api_key="ollama")
```

- **Why:** Browser Use 1.0.12 has no Ollama class. Ollama serves an OpenAI-compatible API, and the
  key can be any text.

### Block 2: a local browser

```python
# Browser Use 1.0 starts a CLOUD browser by default (it needs their API key, and your pages
# would load on their servers). Browser("chromium") runs a local one, on this machine.
agent = Agent(task=lesson.TASK.format(site=site), llm=llm, browser=Browser("chromium"))
```

- **Measured:** with no `browser=`, the run failed with `MissingAPIKeyError: Browser() (a Browser Use
  Cloud browser) needs a Browser Use API key`. A cloud browser could not reach `127.0.0.1` anyway.

### Block 3: the 1.0 result API

```python
history = await agent.run(max_steps=15)
...
print(f"... {history.number_of_steps()} steps, ...")
```

- **Why `number_of_steps()`:** `history.history` was removed in 1.0 (measured: `AttributeError`, with
  the replacement named in the message).

## Try it

1. Run it with `max_steps=3`. Check: it stops before it has all 5 facts.
