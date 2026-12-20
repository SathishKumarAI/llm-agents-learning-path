# `lessons/28_evals/main.py`

## What this file does
It gives an LLM judge 7 real answers, each labelled right or wrong by hand, two times each. It prints
how often the judge agrees with the label, and how often it agrees with itself.

## Why it exists
An LLM judge is a model, so it can be wrong. Before a judge decides what is merged, measure it.

## How to think about it
A judge has two numbers, the same as any classifier:

| Number | Question | Here |
|---|---|---|
| accuracy | does it agree with a person? | right / (answers x repeats) |
| consistency | does it give the same verdict again? | same verdict on both repeats |

A judge with high consistency and low accuracy is wrong in a fixed way: that is often a bad
reference, not a bad model (lesson 28 found two).

## Block by block

### Block 1: real answers

```python
# (case id, answer, correct?). Each answer is real: a model wrote it in lessons 25 to 28.
LABELLED = [
    ("ebike-prices", "Volt Commuter: 2,380. Volt Cargo: 3,150.", True),
    ("ebike-prices", '{"name": "browser_inspect", "parameters": {"selector": "div.price"}}',
     False),
    ...
```

- **Why real answers:** made-up wrong answers are easy to spot. The answers that fooled lesson 25
  and lesson 26's judges are the hard ones: commas, a warning, a lie, a wrong reason.

### Block 2: two verdicts for each answer

```python
verdicts = [bool(judge(...)["score"]) for _ in range(REPEATS)]
right += sum(v == label for v in verdicts)
same += len(set(verdicts)) == 1
```

- **Why 2 and not more:** qwen38-27b takes 13 s to 17 s for each call. 2 repeats show if the judge
  changes its mind; more is better when the judge is fast.

## Try it

1. Add `("no-scooters", "Yes, the Volt Scooter costs 900.", False)`. Run both judges.
