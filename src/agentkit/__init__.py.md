# `src/agentkit/__init__.py`

## What this file does
It makes `src/agentkit/` a Python package, and it holds the package version.

## Why it exists
Python imports a folder as a package only if the build tool finds it. This file marks the
package and gives one place for the version string.

## How to think about it
`agentkit` starts empty. Each lesson adds one module to it only when the code is useful again
later. A lesson script is for learning. A module in `agentkit` is for reuse. Do not put code in
`agentkit` "for later".

## Block by block

### Block 1: the docstring

```python
"""agentkit: the reusable agent core this repo builds one lesson at a time.

Owns: code that the lessons promote and the apps import.
Does not own: lesson demo scripts (see lessons/) or app UIs (see apps/).
"""
```

- **What:** says what the package owns and what it does not own.
- **Why:** each file in this repo starts with this "owns / does not own" header. A reader knows in
  3 lines if their change goes here.

### Block 2: the version

```python
__version__ = "0.1.0"
```

- **What:** the package version.
- **Why it is also in `pyproject.toml`:** `pyproject.toml` is for the installer. This one is for
  code at run time. `tests/test_package.py` checks this value, so a wrong edit fails.

## Try it

1. Run `uv run python -c "import agentkit; print(agentkit.__version__)"`. Check: it prints `0.1.0`.
