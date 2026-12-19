# `lessons/08_coding_tools/test_main.py`

## What this file does
It tests the demo with scripted fake models: the bug is real, a correct edit fixes it, a false
"Fixed." does not, and an edit of a missing file goes back to the model.

## Why it exists
The live run depends on the model. These tests do not. They prove that the judge (`check`) and the
tools do their job, so that a live failure can only be the model's.

## Block by block

### Block 1: a correct fix, scripted

```python
run_agent(
    tmp_path,
    tool_call("read_file", {"path": "shop/pricing.py"}, "c1"),
    tool_call("edit_file", {"path": "shop/pricing.py", "old": BUG, "new": FIX}, "c2"),
    "Fixed.",
)
assert "1 passed" in lesson.check(tmp_path)
```

- **What:** the fake plays what `qwen38-27b` did: read, edit, answer. The real tools change the real
  temp files, and the real test passes.
- **Why different call IDs (`c1`, `c2`):** each tool call needs its own ID, as from a real model.

### Block 2: a false report

```python
answer = run_agent(tmp_path, "Fixed the bug in pricing.py.")
assert answer == "Fixed the bug in pricing.py."
assert "1 failed" in lesson.check(tmp_path)
```

- **What:** the fake only says it fixed the bug. The check still fails.
- **How to think:** this is the `llama3.1:8b` run as a test. It proves the judge does not read the
  agent's words.

## Try it

1. Change `FIX` to `"    return round(reduced * 1.0, 2)"`. Run the tests. Check: still `1 passed`.
   Two different fixes can both be right.
