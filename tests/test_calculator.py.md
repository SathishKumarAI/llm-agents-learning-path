# `tests/test_calculator.py`

## What this file does
It tests that `calculator` does arithmetic right, refuses code, and refuses a huge power.

## Why it exists
The calculator is a security boundary: model text goes in. If someone "simplifies" `_eval` into
`eval`, the arithmetic tests still pass. Only the refusal tests catch it.

## Block by block

### Block 1: arithmetic

```python
@pytest.mark.parametrize(
    ("expression", "expected"),
    [("2 + 3 * 4", "14"), ("(2 + 3) * 4", "20"), ("-7 / 2", "-3.5"), ("2 ** 10", "1024")],
)
```

- **What:** order of operations, brackets, a negative division, and a power.

### Block 2: refusals

```python
@pytest.mark.parametrize(
    "expression", ["__import__('os').system('echo hi')", "open('x')", "a + 1", "[1, 2]"]
)
def test_calculator_refuses_anything_that_is_not_arithmetic(expression):
    with pytest.raises(ValueError, match="only numbers and"):
        calculator.invoke({"expression": expression})
```

- **What:** a shell command, a file open, a name, and a list. Each one must fail.
- **How to think:** for a security check, test the attack, not only the normal input.

## Try it

1. Replace the body of `calculator` with `return str(eval(expression))`. Run this file.
   Check: the arithmetic tests pass and the refusal tests fail. Then put the code back.
