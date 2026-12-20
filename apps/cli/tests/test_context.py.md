# `apps/cli/tests/test_context.py`

## What this file does
It tests `project_prompt`: nothing with no `AGENTS.md`; the file's text inside the tags; a huge file
cut at the cap, with a note.

## Why it exists
The text goes into every model call. Too much of it, or none when there should be some, changes
every answer.

## Block by block

```python
monkeypatch.setattr(config, "PROJECT_PROMPT_MAX_CHARS", 10)
...
assert "x" * 10 + "\n... (AGENTS.md cut at 10 characters)" in text and "x" * 11 not in text
```

- **What:** a 10-character cap, so the test needs no 20,000-character file.
