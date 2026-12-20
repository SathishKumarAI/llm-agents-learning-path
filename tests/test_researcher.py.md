# `tests/test_researcher.py`

## What this file does
It runs a lead agent with the researcher on the real practice site and a scripted model, and checks
that the lead sees the report, while the snapshot stays in the researcher's run.

## Why it exists
The whole point of the researcher is what the lead does **not** see. Only a test that looks at both
message lists can prove it.

## Block by block

```python
assert messages[2].content == REPORT  # the lead saw the report, not the snapshot
assert "Volt Cargo" in str(runs[0][2].content)  # the snapshot stayed in the researcher's run
```

- **What:** the lead's tool result is the 2-line report. The researcher's own tool result (the
  products snapshot) is in `runs`, which the lead never gets.

## Try it

1. Change `make_subagent_tool` to return the researcher's whole message list. Check: the first
   assert fails.
