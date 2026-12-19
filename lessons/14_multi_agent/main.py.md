# `lessons/14_multi_agent/main.py`

## What this file does
It runs one bug-fix task two ways: one agent with all tools, and a supervisor with three subagents
(explorer, coder, reviewer). It prints the tool calls, the input tokens and the test result.

## Why it exists
"Multi-agent" sounds better. This file measures if it is: same task, same model, same check.

## How to think about it
A subagent is a function call with its own memory. It costs one more model loop each time. It pays
back only if it keeps a big context out of the lead agent.

## Block by block

### Block 1: the team

```python
explorer = build_agent(
    model,
    by_name(files, "list_files", "search", "read_file"),
    system_prompt="You find code. Report the file, the line number and the exact line text.",
)
```

- **What:** each subagent is a normal `build_agent` agent with a few tools.
- **Why fewer tools for each:** a smaller tool list is easier for the model to choose from, and it is
  a permission boundary: the explorer cannot edit.
- **Why "report the exact line text":** the coder needs it for `edit_file`, and the supervisor only
  sees this report.

### Block 2: the supervisor

```python
return build_agent(
    model,
    subagents,
    system_prompt=(
        "You lead a small team. You cannot read or change files yourself. Give the explorer, "
        "the coder and the reviewer one clear task at a time, then report the result."
    ),
)
```

- **What:** an agent whose only tools are the three subagents.

### Block 3: run_tests, a narrow shell tool

```python
@tool
def run_tests() -> str:
    """Run the project's tests (python -m pytest -q) and return the last lines."""
    out = run_command(f'"{sys.executable}" -m pytest -q', root)
    return "\n".join(out.splitlines()[-5:])
```

- **What:** a tool with no arguments. It runs one fixed command.
- **Why not `run_command`:** the reviewer needs only one command. A tool with no input cannot be
  turned into another command, so it needs no permission prompt (lesson 09).

### Block 4: the count

```python
def tokens(messages: list[BaseMessage]) -> tuple[int, int]:
    """(total input tokens, the largest input of one model call) for one agent's messages."""
    used = [(getattr(m, "usage_metadata", None) or {}).get("input_tokens", 0) for m in messages]
    return sum(used), max(used, default=0)
```

- **Total:** what you pay. **Largest call:** how close you are to the context limit.
- **Why both:** a team can lower the largest call (good for long tasks) and raise the total (bad for
  cost). You need both numbers to decide.

## Try it

1. Print `log[0]` after the team run. Check: it has the explorer's tool calls, which the supervisor
   never saw.
