# `lessons/06_tools_manual_loop/compare_models.py`

## What this file does
It runs 6 tasks with known answers through `run_agent` for each model you name, and prints a table:
correct answers, tool calls, tool calls that were not needed, crashes and time.

## Why it exists
"Which model is best for tools?" has no answer from a blog. It depends on your tools, your
prompts and your hardware. A small table from your own machine is better than a big table from
someone else's.

## How to think about it
This is the first eval of the course. It has the three parts that every eval has:

1. **Tasks** with an answer that code can check.
2. **A score** for each task: right or wrong, plus the path (how many tool calls).
3. **A table** that compares runs.

Lesson 28 builds the full version: more tasks, an LLM judge, and a CI gate.

## Block by block

### Block 1: checks

```python
def has_number(expected: str) -> Callable[[str], bool]:
    return lambda answer: expected in answer.replace(",", "")


def says_unknown(answer: str) -> bool:
    # The tool knows no Atlantis, so a correct answer gives no population figure.
    return not re.search(r"\d{4,}", answer.replace(",", ""))
```

- **What:** small functions that say if an answer is right.
- **Why `replace(",", "")`:** a model writes "360,660" or "360660". Both are right.
- **Why "no 4-digit number" for Atlantis:** a wrong answer invents a population. A right one says
  unknown in many different words. Checking for the absence of a number is simple and strict.

### Block 2: the tasks

```python
TASKS: list[tuple[str, Callable[[str], bool], bool]] = [
    ("What is the population of Avalon plus Brightwater?", has_number("360660"), True),
    ...
    ("What is the capital of France?", lambda a: "Paris" in a, False),
]
```

- **What:** each task has a question, a check, and "does it need a tool?".
- **Why a task that needs no tool:** a model that calls a tool for everything is slow and costly.
  The `unneeded` column counts that.
- **Why one task with a tool error (Atlantis):** it tests what the model does when a tool says no.

### Block 3: the score

```python
try:
    answer, messages = lesson.run_agent(model, question)
except Exception:  # step limit or a provider error: the task fails
    crashed += 1
    continue
calls = sum(len(getattr(m, "tool_calls", []) or []) for m in messages)
```

- **What:** runs the task, counts the tool calls in the history, checks the answer.
- **Why catch all errors here:** one bad task must not stop the comparison. The crash is counted.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| A model gets 0 tool calls | It writes tool calls as text | See the README: `qwen2.5-coder:14b` does this |
| The first model is slow | Model load | Each model gets a warm-up call that is not timed |
| A run takes minutes | Ollama loads each model into GPU memory | Normal. The 4-model run took 3 min 56 s, most of it loading |

## Try it

1. Add a task: "What is the population of Cedar Falls minus Avalon?". Check: write the expected
   number first (892450), then run.
