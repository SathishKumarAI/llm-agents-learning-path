# Lesson 30: the terminal agent, part 2: permissions

## Goal

At the end of this lesson, you can:

1. Give the terminal agent tools that write files and run commands, safely.
2. Pause a run for the person's yes, in a modal, and resume it.
3. Save "always" answers for the project in `.agent/settings.json`.
4. Test an approval flow headless, with key presses.

## Concept

Lesson 09 built the rules (`Policy`) and the pause (`HumanInTheLoopMiddleware`) for a script that
read answers with `input()`. This lesson puts the same rules behind a real screen.

```mermaid
sequenceDiagram
  participant P as person
  participant A as app (worker)
  participant G as agent (LangGraph)
  P->>A: "Create hello.py, then run it"
  A->>G: turn_events(text)
  G-->>A: ToolCall write_file, then __interrupt__ (Approval)
  A->>P: ApprovalScreen: Allow write_file? [y] [n] [a]
  P->>A: y
  A->>G: turn_events(Command(resume={"decisions": [approve]}))
  G-->>A: ToolResult ok, ToolCall run_command, Approval ...
```

| Call | Decision | Where the rule is |
|---|---|---|
| `read_file`, `list_files`, `search` | run | `default_policy()` |
| `write_file`, `edit_file`, any command | ask | `Policy.decide` |
| `sudo ...`, `rm -rf /`, `curl ... \| sh`, ... | refused, no question | `DENY_PATTERNS` |
| A call the person answered "always" | run | `.agent/settings.json` |

## Code walk

| File | What changed |
|---|---|
| `apps/cli/agent_cli/events.py` (now `src/agentkit/events.py`, lesson 34) | `Approval` event; `request` can be a `Command`; `seen` IDs |
| `apps/cli/agent_cli/widgets.py`, `app.tcss` | `ApprovalScreen` |
| `apps/cli/agent_cli/app.py` | The resume loop, `ask()`, all tools behind `permission_middleware` |
| `apps/cli/agent_cli/settings.py` | `load_policy`, `save_always` |
| `apps/cli/tests/test_approvals.py`, `test_settings.py` | y, n, a, deny; the settings file |

## Run it

```bash
cd some/empty/folder
uv run --project <this repo> agent ollama:qwen38-27b
```

Real runs on 2026-12-19, headless pilot, `qwen38-27b`, task "Create hello.py that prints 'hi from
the agent', then run it with: python hello.py":

| Answers | Questions | Result | Time |
|---|---|---|---|
| y, y | `write_file`, `run_command` | `hello.py` written; `exit 0 hi from the agent` | 9.0 s |
| n | `write_file` | no file. The model: "You declined the file write, I won't retry it. How would you like to proceed?" | 8.7 s |

### What the first runs found

| Found | Fix |
|---|---|
| After a resume, the paused call showed **two** panels, and its tokens were counted twice | `HumanInTheLoopMiddleware` sends the paused `AIMessage` again on resume. `turn_events` skips message IDs it has already seen in the turn |
| A test with the denied command `sudo rm -rf /` was blocked by Claude Code's own safety check | Fair: if the deny rule broke, the test would run it. Tests use `sudo whoami`: the same rule, no harm |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `agent: .../.agent/settings.json: not valid JSON (...)` at start | A broken settings file | Fix or delete the file; the app does not start on a guess |
| The agent asks again for a command you allowed | "Always" saves the exact command | Expected: `pytest -q` and `pytest -q -x` are two commands |
| The agent tries another way after a "no" | The model | The system prompt says not to; the policy still asks for each call |
| A test hangs | `wait_for_complete()` before the key press | Wait for `ApprovalScreen`, press the key, then wait |

## Exercises

1. Add an "Edit" answer: the person changes the command before it runs (`{"type": "edit"}` in
   `HumanInTheLoopMiddleware`). Write the pilot test first.
2. Show the diff of an `edit_file` call in the modal, not the raw JSON.
3. Add `uv run pytest` as a prefix rule in `default_policy()`. Is that safe? (See `SHELL_JOINERS`.)

Next: lesson 31, slash commands: `/help`, `/clear`, `/model`, `/cost`, `/resume`, `/compact`.
