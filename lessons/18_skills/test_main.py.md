# `lessons/18_skills/test_main.py`

## What this file does
It checks the lesson's two skills, the two prompt modes, the zero-refund judge (with the case that
fooled it once), and a scripted agent that loads a skill and reads its examples.

## Why it exists
The score table in the README depends on the judge. A judge needs tests, like any code that decides
what is right.

## Block by block

### Block 1: the judge cases

```python
("you get $310.00 back", False),  # the case that the first check passed by mistake
```

- **What:** a real wrong answer from the live run. It must never pass again.

### Block 2: load, then read

```python
model = fake_model(
    tool_call("load_skill", {"name": "refund-calculator"}, "c1"),
    tool_call("read_skill_file", {"name": "refund-calculator", "path": "examples.md"}, "c2"),
    "1232.5",
)
```

- **What:** the fake does what the real model can do: load the steps, then read the examples. The
  real tools read the real files.

## Try it

1. Add a case `("$0.50 back", False)` to the judge test. Check: does it pass? Decide if it should.
