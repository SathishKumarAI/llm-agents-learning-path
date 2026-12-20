# Lesson 31: the terminal agent, part 3: slash commands and saved sessions

## Goal

At the end of this lesson, you can:

1. Add slash commands that act on the session, not on the task.
2. Save every conversation to SQLite, and open an old one after a restart.
3. Change the model in the middle of a conversation.
4. Make room in the context with a summary that keeps the last turn whole.

## Concept

A line that starts with `/` never goes to the model. Code does it: it is instant, exact and free.

| Command | What it does | How |
|---|---|---|
| `/help` | Lists the commands | Prints the `COMMANDS` table |
| `/clear` | Starts a new conversation | A new thread ID; the old thread stays in SQLite |
| `/model x` | Changes the model | A new agent on the same checkpointer and thread |
| `/cost` | Tokens, and the cost if the price is known | Counts from each `Done` event; `config.PRICES` |
| `/resume`, `/resume n` | Lists saved conversations, opens one | `checkpointer.alist`, then draws the messages |
| `/compact` | Old turns become one summary | `RemoveMessage(id=REMOVE_ALL_MESSAGES)` + summary + the last turn |

```mermaid
flowchart LR
  I[Enter] --> Q{"starts with / ?"}
  Q -->|yes| C["commands.py: run_command"]
  Q -->|no| T["run_turn: the model"]
  C --> S[("AsyncSqliteSaver: .agent/memory.sqlite")]
  T --> S
```

## Code walk

| File | What changed |
|---|---|
| `apps/cli/agent_cli/commands.py` | The command table and each command |
| `apps/cli/agent_cli/sessions.py` | `open_saver`, `SessionsMixin`: history, sessions, replay |
| `apps/cli/agent_cli/app.py` | Input routing, the agent is built at start by `factory`, `note()` |
| `src/agentkit/config.py` | `PRICES`: only checked prices; local models cost 0 |
| `apps/cli/tests/test_commands.py` | Each command in the real app, sessions across restarts |

## Run it

```bash
uv run agent ollama:qwen38-27b
```

Real run on 2026-12-19, headless pilot, `qwen38-27b`, a temporary project folder:

| Input | Result | Time |
|---|---|---|
| "My project is called Kestrel. Remember that." | "Got it, the project is **Kestrel**." | 8.1 s |
| "I prefer tabs over spaces." | Asked to `write_file`; answer `n`. "I'll just remember your preference" | 12.4 s |
| `/cost` | `4,453 input + 690 output tokens. Cost: $0.0000` | 0.4 s |
| `/compact` | `Compacted 2 messages into one summary; kept the last turn.` | 6.6 s |
| "What is my project called, and what do I prefer?" | "Project name: Kestrel. Your preference: Tabs over spaces" | 4.6 s |
| `/clear`, then `/resume`, `/resume 1` | The old conversation is listed and drawn again | 0.4 s to 0.6 s |

The fact from turn 1 survived the compaction: it was in the summary.

### What the runs found

| Found | Fix |
|---|---|
| Every test failed: `AttributeError: 'function' object has no attribute 'system'` | A method named `log()` hid Textual's `App.log` logger. It is `chat_log()` now |
| The live run "hung" for 25 min on turn 2 | Not a bug: qwen asked to write a file to remember "tabs", and the script never answered the modal. A dump of the asyncio tasks showed the `ApprovalScreen` |
| After `/compact`, `/resume` used the summary as the title | Titles skip the summary message (test red, then green) |
| The read of the history after the app stopped: `ValueError: no active connection` | The SQLite connection closes with the app. Read it while the app runs |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `/cost` says "no price for this model in config.PRICES" | A hosted model with no checked price | Add the price from the provider's page, with the date |
| A script that drives the app waits for ever | A tool call is waiting for its approval | Answer each `ApprovalScreen` |
| The process does not exit after a script | An `aiosqlite` connection was not closed; its thread keeps Python alive | Close it (the app does it in `on_unmount`) |
| `/compact` with one turn | Nothing to compact | It says so, and changes nothing |

## Exercises

1. Add `/undo`: remove the last turn. Keep a tool call and its result together.
2. Show each saved conversation's date in `/resume`.
3. Make `/compact` run by itself when the history passes `config.SUMMARY_TRIGGER_TOKENS` (lesson 10's
   `compaction()` middleware does this).

Next: lesson 32, project context: `AGENTS.md`, a todo tool, plan mode.
