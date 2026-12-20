# `evals/run.py`

## What this file does
The eval gate. It runs each case of `shop.jsonl` through a browser agent, checks each run with the
code judges and an LLM judge, prints a table, and exits with 1 when the pass rate is below `--min`.

## Why it exists
A change to a prompt, a tool or a model can make the agent worse with no error. The gate turns
"worse" into a failed command, before the change is merged.

## How to think about it
A case passes only when **all** its checks pass: the code judges and the LLM judge. The code judges
cannot be fooled; the LLM judge catches what code cannot see (a wrong reason, a dishonest answer).

## Block by block

### Block 1: the LLM judge

```python
judge = get_model(args.judge, temperature=0) if args.judge else model
llm_judge = create_llm_as_judge(prompt=CORRECTNESS_PROMPT, judge=judge, feedback_key="llm")
```

- **What:** `openevals` gives a judge from a prompt and a model. `CORRECTNESS_PROMPT` asks: is the
  answer accurate and complete, compared with the reference?
- **Why `--judge`:** measured, llama3.1:8b as the judge failed a correct summary ("The output
  contains factual errors and inaccuracies"). Lesson 28 measures each judge.

### Block 2: the exit code

```python
return 0 if rate >= args.min else 1
```

- **What:** CI, a pre-merge hook or a person reads one number: 0 or 1.

## How to use it in CI
The CI here has no model, so it tests the gate with a scripted model
(`tests/test_evals.py::test_the_gate_exits_1_below_the_minimum`). To gate a real model, add a job
that has a model key as a secret and runs:

```bash
uv run python evals/run.py anthropic:claude-sonnet-5-5 --min 0.8
```

## Try it

1. Run `uv run python evals/run.py ollama:llama3.1:8b --no-llm-judge`. Check: the exit code is 1.
