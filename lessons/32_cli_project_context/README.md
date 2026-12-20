# Lesson 32: the terminal agent, part 4: project context, todos, plan mode

## Goal

At the end of this lesson, you can:

1. Give the agent a project's own rules with `AGENTS.md`.
2. Let the agent keep a visible plan with a todo list.
3. Run in plan mode: the agent reads and plans, and changes nothing.

## Concept

| Feature | How | Who decides |
|---|---|---|
| `AGENTS.md` | Read at start, cut at 20,000 characters, added to the system prompt in tags | The project |
| Todo list | LangChain's `TodoListMiddleware` (the `write_todos` tool); the CLI shows the list above the status line | The agent |
| Plan mode | `/plan` sets `Policy.plan_mode`; `DenyMiddleware` refuses every tool that is not read-only | The person |

```mermaid
flowchart TD
  A["AGENTS.md"] --> P[system prompt]
  P --> M[model]
  M -->|write_todos| T["#todos list"]
  M -->|read_file, search| R[runs]
  M -->|write_file, run_command| D{"plan mode?"}
  D -->|on| X["refused: 'describe it in the plan'"]
  D -->|off| Q[asks the person: lesson 30]
```

Plan mode wins over "always": "always" is a rule for the project, plan mode is a rule for this task.

## Code walk

| File | What changed |
|---|---|
| `apps/cli/agent_cli/context.py` | `project_prompt(root)` |
| `src/agentkit/permissions.py` | `READ_ONLY_TOOLS`, `Policy.plan_mode`, the refusal, no question in plan mode |
| `apps/cli/agent_cli/commands.py` | `/plan` |
| `apps/cli/agent_cli/widgets.py`, `app.tcss` | `TodoList` |
| `apps/cli/agent_cli/app.py` | `TodoListMiddleware`, the project prompt, the plan mode status |
| `apps/cli/tests/test_plan_mode.py`, `test_context.py` | The flow in the real app; the file and its cap |

## Run it

```bash
cd your/project      # with an AGENTS.md
uv run --project <this repo> agent ollama:qwen38-27b
```

Real run on 2026-12-19, headless pilot, `qwen38-27b`. The project: a small `app.py`, and an
`AGENTS.md` that says "This project is called Wren" and "Every plan ends with the step: run
`python app.py` to check".

| Input | Result | Time |
|---|---|---|
| "What is this project called?" | "This project is called **Wren** (per AGENTS.md)." | 9.5 s |
| `/plan` | `Plan mode on: the agent reads and plans; writes and commands do not run.` | 0.5 s |
| "Add a --verbose flag to app.py. Make a plan with write_todos first, then do it." | `list_files`, 2 `read_file`, `write_todos`, `write_file` refused, `write_todos` again. "The plan is ready: turn off plan mode (`/plan`) and I'll apply the change and run `python app.py` to verify." | 19.2 s |
| `/plan` | Plan mode off | 0.5 s |

The todo list at the end:

```text
[~] Add --verbose flag to app.py using argparse (blocked: plan mode on)
[ ] Run `python app.py` to check
```

`app.py` was not changed. The plan's last step came from `AGENTS.md`. After the refusal, the model
marked its own todo "blocked" and asked for `/plan`: the refusal message told it what to do.

### What the tests found

| Found | Fix |
|---|---|
| The todo list showed " Read app.py" with no mark | Textual read `[x]` as markup. `TodoList` uses `markup=False` |
| In plan mode, the person would be asked about a write that is then refused | `HumanInTheLoopMiddleware` asks before the tool runs. The ask predicate is off in plan mode |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| The agent ignores `AGENTS.md` | The file is not in the folder where `agent` started | Start the agent in the project root |
| An `AGENTS.md` that you did not write tells the agent to do something odd | A cloned repo | Read `AGENTS.md` first. Writes and commands still ask |
| The agent loops on a refused write in plan mode | A weak model | The message says "describe it in the plan"; use a stronger model, or `/plan` off |

## Exercises

1. Read `AGENTS.md` from the parent folders too, nearest last (Claude Code does this with
   `CLAUDE.md`).
2. Show the number of done todos in the status line: "2/5 done".
3. In plan mode, allow `run_command` for read-only commands like `git status`. Which policy rule
   do you reuse?

Next: lesson 33, extensions: `/skills`, `/plugin install`, `/mcp`, `/browser`.
