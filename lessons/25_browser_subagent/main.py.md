# `lessons/25_browser_subagent/main.py`

## What this file does
It runs one browser task two ways (one agent with the browser tools; a lead agent with only the
researcher subagent) and prints the facts found, the time, and the tokens of each agent.

## Why it exists
Lesson 14 measured a subagent on a small coding task, where it did not pay. This lesson measures it
where it should pay: browsing, where each action adds a snapshot to the context.

## Block by block

### Block 1: facts as parts

```python
# Each fact is a set of parts that must all appear. The lead rewrote "Shipped on 2026-05-20" as
# "Shipped (2026-05-20)": the same fact, which an exact-phrase judge scored as wrong.
FACTS = [("2380",), ("3150",), ("shipped", "2026-05-20"), ("out for delivery",), ("being packed",)]


def score(answer: str) -> int:
    # Remove thousands commas: the first judge scored "3,150" as a miss for "3150".
    text = answer.replace(",", "").lower()
    return sum(all(part in text for part in fact) for fact in FACTS)
```

- **What:** a fact counts if all its parts are in the answer, with no thousands commas.
- **History:** two versions of this judge were wrong. The first scored a right answer 2/5 (commas);
  the second 4/5 (rewording). Each fix came from reading the answer, not the score.

### Block 2: the two modes

```python
if mode == "one agent":
    agent = build_agent(model, make_browser_tools(browser), system_prompt=RESEARCHER)
else:
    agent = build_agent(
        model,
        [make_browser_researcher(model, browser, runs.append)],
        ...
    )
```

- **Why the one agent gets the researcher's prompt:** both do the same browsing with the same rules.
  The only difference is who holds the snapshots.

## Try it

1. Make the task longer: add orders 7, 13 and 15 two more times. Check: the one agent's largest call
   grows; the lead's stays near 700.
