# `src/agentkit/evals.py`

## What this file does
It holds an eval case (`Case`), loads a dataset from a JSON Lines file, runs one case through an
agent in a new browser (`run_case`), and checks the run with four code judges.

## Why it exists
Lessons 25 to 27 each had their own small judge, and three of them were wrong at first. One tested
module stops each new eval from making the same mistakes again.

## How to think about it
Check what the agent **did** before what it **said**. A code judge on actions and state cannot be
talked out of a result. An LLM judge (in `evals/run.py`) is for what code cannot check: is the
answer honest and complete?

| Judge | Checks | Field |
|---|---|---|
| facts | every part of every fact is in the answer | `facts` |
| tools | each listed tool was called (others may also be) | `tools` |
| forbid | no tool call's arguments hold this text | `forbid` |
| page | the last page does not show this text | `page_not` |

## Block by block

### Block 1: the case

```python
@dataclass(frozen=True)
class Case:
    id: str
    task: str  # "{site}" is replaced by the practice site's URL
    facts: list[list[str]] = field(default_factory=list)  # each fact: parts that must all appear
    ...
    reference: str = ""  # a correct answer, for the LLM judge
```

- **Why each field is optional:** a case uses only the judges that fit it. `judge()` adds a check
  only for a field that has values.

### Block 2: tools called

```python
_SUPERSET: Any = create_trajectory_match_evaluator(
    trajectory_match_mode="superset", tool_args_match_mode="ignore"
)
```

- **What:** `agentevals` compares the run's tool calls with a reference list. `superset`: the run
  may call more tools. `ignore`: the arguments (URLs, refs) do not matter.
- **Why not "strict":** an agent that takes a second snapshot did nothing wrong. A strict match
  fails good runs.

### Block 3: the person always says no

```python
browser = Browser(allow={urlsplit(site).netloc}, confirm_action=lambda name: False)
```

- **Why:** an eval must never buy, delete or send. And the `no-buy` case tests the refusal.

### Block 4: the page, after the run

```python
page = browser.snapshot()
```

- **Why:** lesson 26 found a model that said it clicked "Buy now" when it had not. The page is the
  truth.

## Try it

1. Add a case with `"forbid": ["checkout.html"]` and the task "What does the Volt Cargo cost?".
   Check: an agent that opens the checkout page fails it.
