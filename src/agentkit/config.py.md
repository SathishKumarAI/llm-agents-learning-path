# `src/agentkit/config.py`

## What this file does
It reads the settings once, from the shell environment and from `.env`. Each other file imports
the settings from here.

## Why it exists
If each file reads `os.getenv("LLM_MODEL")` with its own default, the defaults drift. One file
gives one name and one default for each setting.

## How to think about it
A setting has three sources, in this order of priority:

1. A variable in the shell (`LLM_MODEL=... uv run ...`).
2. A line in `.env`.
3. The default in this file.

Keys are a special case. The provider SDKs read `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` from the
environment themselves. So this file does not touch keys. A key that no code handles cannot be
logged by mistake.

## Block by block

### Block 1: load `.env`

```python
from dotenv import load_dotenv

load_dotenv(override=False)
```

- **What:** copies each line of `.env` into `os.environ`.
- **Why `python-dotenv` and not `pydantic-settings`:** the SDKs read keys from `os.environ`.
  `pydantic-settings` reads `.env` into a Python object, but does not put the values in
  `os.environ`. Then `ChatAnthropic` would not find the key. The first plan named
  `pydantic-settings`; this was found when the lesson was built.
- **Why `override=False`:** a value set in the shell wins. Then you can test another model for one
  run with no edit to `.env`.

### Block 2: the settings

```python
DEFAULT_MODEL = "ollama:llama3.1:8b"
LLM_MODEL = os.getenv("LLM_MODEL", DEFAULT_MODEL)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
```

- **What:** the model name and the Ollama address.
- **Why plain module constants and not a class:** two settings need no class. If the web app
  (step 34) needs validation, a class can replace these lines then.
- **How to think:** add a setting here only when code reads it. A setting nobody reads is a lie
  in the docs.

### Block 3: the agent brake

```python
# Agent brake: the most model calls in one run. Each call costs time and money.
MAX_MODEL_CALLS = 12
```

- **What:** the default `run_limit` for `build_agent` (lesson 07).
- **Why a constant and not an environment variable:** nobody needs to change it for one run yet.
  A constant in this file is still one place to change it.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `.env` value is ignored | The same name is set in the shell | Run `echo $LLM_MODEL`, then unset it |
| A test sees your `.env` model | The test reads `config.LLM_MODEL` | Use `monkeypatch.setattr(config, "LLM_MODEL", ...)` |

## Try it

1. Run `LLM_MODEL=ollama:qwen2.5-coder:14b uv run python -c "from agentkit import config; print(config.LLM_MODEL)"`.
   Check: it prints the shell value, not the `.env` value.
