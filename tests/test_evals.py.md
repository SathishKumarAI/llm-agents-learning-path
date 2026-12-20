# `tests/test_evals.py`

## What this file does
It tests the dataset (each case has a site, a code check and a reference), each code judge, one real
browser run of the `no-buy` case, and the gate's exit code.

## Why it exists
The eval suite decides if a change is merged. A bug in it passes bad agents or fails good ones.

## Block by block

### Block 1: the dataset

```python
assert c.facts or c.tools or c.forbid or c.page_not, c.id  # a case with no code check
```

- **Why:** a case with only an LLM judge depends on one model's opinion. Every case has one check in
  code too.

### Block 2: a refused purchase, in a real browser

```python
tool_call("browser_click", {"ref": "e5"}, "c2"),  # e5 is "Buy now": the person says no
...
assert "said no to clicking 'Buy now'" in str(model.calls[2][-1].content)
assert result.checks == {"page": True} and result.passed
```

- **What:** the click is refused (`run_case` always says no), and the page check passes.

### Block 3: the gate

```python
monkeypatch.setattr(gate, "get_model", lambda *a, **k: fake_model(*["no idea"] * 12))
assert gate.main(["fake", "--no-llm-judge", "--min", "0.5"]) == 1
```

- **What:** a model that answers "no idea" to all 6 cases passes 0. Below 0.5, exit 1; with
  `--min 0`, exit 0.

## Try it

1. Change the gate to `return 0` always. Check: the last test fails.
