# `tests/test_package.py`

## What this file does
It checks that `agentkit` installs and imports.

## Why it exists
It is the smallest test that can fail. It proves that the test setup works before any real code
exists: `uv sync` installed the package, and pytest found the test.

## How to think about it
Karpathy's rule: before you trust a big system, make the smallest version work end to end.
A one-line test that passes in CI proves the whole chain: install, import, test, report.

## Block by block

### Block 1: the test

```python
import agentkit


def test_package_imports_and_has_version():
    assert agentkit.__version__ == "0.1.0"
```

- **What:** imports the package and checks the version.
- **Why the name is long:** a test name says what failed. When it fails, you read
  `test_package_imports_and_has_version` and you know the problem without opening the file.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError` | Package not installed | Run `uv sync` |
| Version mismatch | `__version__` changed and the test did not | Change both in the same commit |

## Try it

1. Change the expected version to `"9.9.9"`. Run `uv run pytest tests/test_package.py`.
   Check: it fails and shows both values. Then change it back.
