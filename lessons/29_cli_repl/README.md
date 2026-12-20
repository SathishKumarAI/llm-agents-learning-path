# Lesson 29: the terminal agent, part 1: the REPL

## Goal

At the end of this lesson, you can:

1. Run a coding agent in your terminal with `uv run agent`.
2. Stream the reply as Markdown, token by token.
3. Show each tool call as a panel, with its result inside.
4. Test a terminal UI headless, with no terminal and no model.

## Concept

From this lesson on, the code is a product in `apps/cli/`, not a script in this folder. Each lesson
from 29 to 33 adds one feature to it.

```mermaid
flowchart LR
  I[Input: Enter] --> W["worker: run_turn"]
  W --> E["events.py: turn_events()"]
  E -->|Text| M["AssistantMessage (Markdown stream)"]
  E -->|ToolCall| P["ToolPanel (closed)"]
  E -->|ToolResult| P
  E -->|Done| S["status: model, tokens"]
```

| Choice | Why |
|---|---|
| Textual 8.2.8 | A full terminal app: widgets, CSS, key bindings, a headless test pilot |
| Two stream modes | `messages` for tokens; `updates` for whole tool calls |
| One events module | The UI never reads LangGraph's stream format; the web app can reuse it |
| `InMemorySaver`, one thread for each start | The conversation remembers earlier turns. Saved sessions come with `/resume` (lesson 31) |
| Read-only tools | Writes and shell commands need a permission prompt first (lesson 30) |

## Code walk

See `apps/cli/README.md` for the change -> file table.

## Run it

```bash
uv run agent ollama:qwen38-27b
```

Real run on 2026-12-19, headless pilot, `qwen38-27b`, in this repo:

| Turn | Question | Tool calls | Time |
|---|---|---|---|
| 1 | "What does src/agentkit/evals.py own? Read it first." | `read_file` | 10.3 s |
| 2 | "And what does it NOT own?" | none: it used turn 1 | 4.2 s |

Status line after 2 turns: `ollama:qwen38-27b | 4,869 tokens this session`. The text was not shown
twice, and the second answer used the first turn's file.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `Error: ... connection refused` in the log | Ollama is not running | Start it, and ask again: the app stays open |
| Tool output shows strange colours | Textual reads `[...]` as markup | `markup=False` on every widget with model or tool text |
| ruff sorts `agent_cli` with third-party imports | It is in `apps/cli`, not `src` | `known-first-party` in `pyproject.toml` |
| A second question waits | One turn at a time (`exclusive=True`, input disabled) | Wait for the reply |

## Exercises

1. Add a key binding `ctrl+l` that clears the log. Write the pilot test first.
2. Show the time of each turn in the status line.
3. Open every tool panel when its result is an error.

Next: lesson 30, the permission prompt, and write and shell tools.
