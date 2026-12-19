# `lessons/19_hooks/main.py`

## What this file does
It gives an agent the file tools with the lesson's hooks, asks it to write a file with an API key
and a Python file on one line, and prints what the hooks did.

## Why it exists
A hook is easy to write and easy to get wrong. This file shows three real hooks in one run, and the
model's reaction to each.

## How to think about it
The agent does not know that hooks exist. It only sees tool results: a block reason, or feedback.
Write hook messages for the model: say what was wrong and what to do instead.

## Block by block

### Block 1: hooks with variables

```python
env = {"PYTHON": sys.executable, "HOOKS": str(HERE / "hooks")}
hooks = load_hooks(HERE / "hooks.json", env=env)
```

- **What:** `hooks.json` has `${PYTHON}` and `${HOOKS}`. They become this Python and this folder.
- **Why not `python` in the file:** `python` on `PATH` may be another Python, with no `ruff`.

### Block 2: the hooks run in the project folder

```python
middleware=[hook_middleware(hooks, root)],  # hooks run in the project folder
```

- **What:** `root` is the hooks' working folder. So `format_python.py` finds `calc.py` by its
  relative path, and `log_calls.py` writes `.agent/` in the project.

## Try it

1. Change the task to ask for a file `.env` with the key. Check: the hook blocks it (the content has
   the key), even though `.env` is not a Python file.
