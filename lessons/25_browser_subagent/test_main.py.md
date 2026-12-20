# `lessons/25_browser_subagent/test_main.py`

## What this file does
It tests the judge with the answers that fooled it, and the token count.

## Why it exists
The judge decides every number in the README. The two wrong answers it gave in the live runs are
now test cases, so it cannot make them again.

## Block by block

```python
("Volt Commuter 2,380 and Volt Cargo 3,150", 2),  # thousands commas: the first judge missed
("Order 7: Shipped (2026-05-20)", 1),  # the lead's rewording: the second judge missed
("Order 7 shipped", 0),  # no date: not the full fact
```

- **Why the last case:** a looser judge would pass "shipped" with no date. A fact with a missing
  part is not the fact.

## Try it

1. Add `("Order 13 is out for delivery", 1)`. Check: it passes.
