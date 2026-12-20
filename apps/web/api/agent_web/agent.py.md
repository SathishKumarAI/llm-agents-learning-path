# `apps/web/api/agent_web/agent.py`

## What this file does
`make_agent(checkpointer, model, root)` builds the web agent: the five file tools on one folder,
the calculator, and the lesson 09 permission rules.

## Why it exists
The web agent has fewer powers than the terminal agent. This file is where that choice is made,
in one place.

## How to think about it
Start from the risk. A web page can be open to other people, and text in a file can hold
instructions. So the agent can read and do math with no question. A change to a file waits for
the person's yes. There is no shell at all.

| Tool | Decision | Rule |
|---|---|---|
| `read_file`, `list_files`, `search`, `calculator` | runs | `default_policy().allow_tools` |
| `write_file`, `edit_file` | asks | a tool that is not allowed asks |

## Block by block

### Block 1: the tools and the rules

```python
tools = [*make_file_tools(root), calculator]
return build_agent(
    get_model(model, temperature=0) if isinstance(model, str) else model,
    tools,
    system_prompt=SYSTEM,
    middleware=permission_middleware(default_policy(), tools),
    checkpointer=checkpointer,  # holds the history, and a paused run until the resume
)
```

- **What:** the same `build_agent` and `permission_middleware` as the CLI. Only the tool list and
  the prompt are different.
- **Why `model` is a model or a name:** tests give a scripted model. The web app gives a name
  from the UI's picker (lesson 35). The default name is `LLM_MODEL`.
- **Why `checkpointer` is the first parameter:** `create_app` calls `agent_factory(saver, name)`.
  The checkpointer is the one thing the app must give.
- **Why the file tools still include writes:** the plan says writes go behind approvals. The
  policy makes them ask. `resolve_inside` keeps every path inside `root`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `... is outside the project folder` | The model asked for a path outside `WEB_FILES_ROOT` | Expected: the guard works |
| The agent reads the wrong folder | `WEB_FILES_ROOT` is not set, so it is the start folder | Set `WEB_FILES_ROOT` in `.env` |

## Try it
1. In a test, add `"write_file"` to the allowed tools of the policy. Check: the write runs with no
   `approval` event. Then remove it again.
