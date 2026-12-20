# `apps/web/api/agent_web/__init__.py`

## What this file does
It holds only a docstring. It makes `agent_web` a package, so `agent-web = "agent_web.app:main"`
in `pyproject.toml` can find it.

## Why it exists
Without it, hatch and pyright do not see `agent_web` as one package.

## How to think about it
Keep package files empty. Code in `__init__.py` runs on every import of any module in the package.

## Block by block

```python
"""agent_web: the web API for the agent (lesson 34). FastAPI, server-sent events, Postgres history.
```

- **What:** the package's one-line summary. `README.md` beside it says which file owns what.

## Try it
1. Run `uv run python -c "import agent_web; print(agent_web.__doc__)"`. Check: it prints the line.
