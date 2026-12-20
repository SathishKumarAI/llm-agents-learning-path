# `apps/cli/tests/test_app.py`

## What this file does
It runs the app headless with Textual's `run_test()` pilot: it types a question, presses Enter, waits
for the worker, and reads the widgets.

## Why it exists
It checks the CLI the way a person uses it (keys in, screen out), in CI, with no terminal.

## Block by block

```python
await pilot.click("#prompt")
await pilot.press(*text, "enter")
await app.workers.wait_for_complete()
```

- **What:** `press(*text)` types each character. `wait_for_complete()` waits for the turn worker.

```python
class Broken:
    async def astream(self, *args, **kwargs):
        raise ConnectionError("Ollama is not running")
```

- **What:** a model that fails. The test checks the error line, and that the input is enabled again.
