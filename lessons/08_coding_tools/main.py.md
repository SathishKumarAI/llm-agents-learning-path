# `lessons/08_coding_tools/main.py`

## What this file does
It makes a small Python project with one planted bug in a temp folder, gives an agent the file tools
for that folder, asks it to fix the bug, and then runs the project's test with its own code.

## Why it exists
"Fix this bug" is the main job of a coding agent. This file is the smallest complete version of
that job, with a result that a machine can check.

## How to think about it
Three parts, and keep them apart:

1. **The world** (`make_project`): files that exist before the agent starts.
2. **The agent**: it can only change the world through tools.
3. **The judge** (`check`): your code looks at the world after the agent stops.

The agent never judges itself. In the real run, `llama3.1:8b` said it had fixed the bug, and
`check` showed that the test still failed.

## Block by block

### Block 1: the project

```python
PROJECT = {
    "shop/pricing.py": (
        "def final_price(price: float, discount: float) -> float:\n"
        '    """Price after a discount. discount is a fraction: 0.2 means 20% off."""\n'
        "    reduced = price - price * discount\n"
        "    return round(reduced - price * discount, 2)\n"
    ),
    ...
}
```

- **What:** three files as a dict of path to text. The bug: the discount is subtracted two times.
- **Why a dict in code and not files on disk:** each run starts from the same clean state in a new
  temp folder. A run can never change the lesson's own files.

### Block 2: the judge

```python
def check(root: Path) -> str:
    """Our code runs the test, not the model: the result must not depend on what the model says."""
    return run_command(f'"{sys.executable}" -m pytest -q tests', root).splitlines()[-1]
```

- **What:** runs pytest in the project folder and returns the last line (`1 failed ...` or
  `1 passed ...`).
- **Why `sys.executable`:** the same Python that runs the lesson, so pytest is the same version.
- **Why our code calls `run_command` and the agent does not get it:** the agent has no shell in this
  lesson. Lesson 09 adds approval first.

### Block 3: the run

```python
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    make_project(root)
    print("before:", check(root))

    agent = build_agent(model, make_file_tools(root), system_prompt=SYSTEM)
    result = agent.invoke({"messages": [("user", TASK)]})
```

- **What:** a new temp folder, the project, a check before, the agent with file tools for this
  folder only, then the task.
- **Why `make_file_tools(root)`:** the tools are bound to one folder. The agent cannot even name
  another folder in a way that works.
- **Why check before:** proof that the bug is real. If the test passed before, a pass after would
  prove nothing.

### Block 4: the prompts

```python
SYSTEM = (
    "You are a coding agent. Use list_files, search and read_file to look before you change "
    "anything. Use edit_file for small changes. Paths are relative to the project folder."
)
```

- **Why "look before you change":** the small model did not look, and it guessed a file name. The
  large model listed the files first. The rule helps, but it does not force. Only the check does.

## Try it

1. Remove "Change only the line that is wrong" from `TASK`. Run with `qwen38-27b`. Check: compare
   the `edit_file` call with the run in the README.
