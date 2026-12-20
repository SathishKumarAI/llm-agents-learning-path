# `tests/test_browser_safety.py`

## What this file does
It tests the lesson 26 rules in a real browser: a risky click asks and a "no" stops it; with no one
to ask, it is refused; a normal click needs no question; a trace file is written; PII is masked
before the model sees it; a click on a parent of a risky button asks, with a short name.

## Why it exists
Each rule protects money or personal data. Each one gets a test that fails if the rule goes away.

## Block by block

### Block 1: a "no" stops the click

```python
with pytest.raises(PermissionError, match="said no to clicking 'Buy now'"):
    b.click(ref(page, 'button "Buy now"'))
assert "Order placed" not in b.snapshot()
```

- **What:** the error, and the page state. The page is the proof that no click happened.

### Block 2: what the model sees

```python
seen = str(model.calls[1][-1].content)  # the tool result as the model got it
assert "4111 1111 1111 1111" not in seen and "ada.rao@example.com" not in seen
assert "Volt Cargo" in seen  # the rest of the page is still there
```

- **Why the second assert:** a mask that removes the whole page also passes the first one.

### Block 3: a click on a parent

```python
with pytest.raises(PermissionError):
    b.click(ref(page, "generic"))
...
assert asked and len(asked[0]) <= 61 and "4111" not in asked[0]
```

- **Found live:** llama3.1:8b clicked the page's container. The rule asked (right), but the question
  held the whole page text with the card number (wrong).

### Block 4: the check before the click (lesson 36)

```python
assert b.risky(ref(page, 'button "Buy now"')) == "Buy now"
assert b.risky(ref(page, 'button "Save for later"')) is None
```

- **What:** `risky(ref)` uses the same rule as `click`, with no click. A bad ref gives None: the
  click itself then gives the clear error.

## Try it

1. Set `RISKY_WORDS` to `()` in `config.py`. Check: four tests fail.
