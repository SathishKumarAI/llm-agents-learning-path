# `lessons/18_skills/main.py`

## What this file does
It asks 3 questions in 3 modes (no skills, all skill bodies in the prompt, load on demand), scores
each answer with a check, and prints the tokens and the time.

## Why it exists
"Skills make the agent better" is a claim. This file measures it, and it measures the cost of the
two ways to give skills to a model.

## How to think about it
A skill is a prompt that you do not always send. The question is: is it cheaper to send all of them
each time, or to send a short menu and let the agent ask for one? The answer depends on how many
skills there are, and how long they are.

## Block by block

### Block 1: the three modes

```python
def system_prompt(mode: str) -> str:
    skills = discover_skills(SKILLS)
    if mode == "none":
        return BASE
    if mode == "inline":  # every skill body, in every call
        return BASE + "\n\n" + "\n\n".join(s.body() for s in skills)
    return BASE + "\n\n" + skills_prompt(skills)  # "load": one line for each skill
```

- **What:** the same base prompt, plus nothing, all bodies, or a menu.
- **Why "load" also gets two tools:** `run_mode` adds `make_skill_tools(...)` only in that mode.

### Block 2: the judge

```python
# A zero amount, but not the "0.00" inside "$310.00" (the first check passed that).
lambda a: (
    "no refund" in a.lower() or bool(re.search(r"(?<![\d.,])\$?0(\.00)?(?![\d.])", a))
),
```

- **What:** the answer says "no refund", or has a 0 that is not part of a bigger number.
- **`(?<![\d.,])`:** no digit, dot or comma just before the 0. So `$310.00` does not match.
- **History:** the first check was `"0.00" in answer`. It scored a wrong answer ($310) as right.

## Try it

1. Change the judge back to `lambda a: "0.00" in a`. Run `uv run pytest lessons/18_skills`.
   Check: the `$310.00` case fails.
