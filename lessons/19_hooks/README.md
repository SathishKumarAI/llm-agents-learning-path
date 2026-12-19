# Lesson 19: hooks

## Goal

At the end of this lesson, you can:

1. Run your own command before and after each tool call, set in a JSON file.
2. Block a call from a hook (exit 2), and give the model the reason.
3. Give the model feedback after a call (a `PostToolUse` hook with exit 2).
4. Choose what a hook does when it fails or hangs.

## Concept

Middleware (lesson 07) is Python inside the agent. A **hook** is a command outside it: any language,
set in a file, changed without touching the agent's code. Claude Code has the same idea, with the
same names (`PreToolUse`, `PostToolUse`) and the same exit-code rules.

```mermaid
sequenceDiagram
  participant M as model
  participant H as hook_middleware
  participant P as PreToolUse hooks
  participant T as tool
  participant Q as PostToolUse hooks
  M->>H: write_file(settings.py, "API_KEY = 'sk-...'")
  H->>P: stdin: {"tool_name": "write_file", "tool_input": {...}}
  P-->>H: exit 2, stderr: "settings.py would contain an OpenAI-style API key ..."
  H-->>M: "Blocked by hook: ..." (the tool never runs)
  M->>H: write_file(calc.py, "def add(a,b):return a+b")
  H->>P: exit 0
  H->>T: run
  T-->>H: "wrote 24 characters"
  H->>Q: stdin: {..., "tool_response": "wrote 24 characters"}
  Q-->>H: exit 2, stderr: "calc.py was reformatted by ruff ..."
  H-->>M: "wrote 24 characters\n\nHook feedback: calc.py was reformatted ..."
```

| Exit code | `PreToolUse` | `PostToolUse` |
|---|---|---|
| 0 | the call runs | nothing more |
| 2 | **blocked**; stderr is the reason | stderr is added to the result as feedback |
| other, or a timeout | **blocked** (here); not blocked in Claude Code | ignored |

**Why a failed hook blocks here.** In Claude Code, a hook that crashes does not block. This course
blocks: a security hook that crashes must not let the call through. A broken hook is then loud
(every call is blocked) instead of silent.

## Code walk

| File | What it does |
|---|---|
| `hooks.json` | Which hooks run for which tools (`matcher` is a regular expression on the tool name) |
| `hooks/block_secrets.py` | PreToolUse: block a write that contains a key |
| `hooks/format_python.py` | PostToolUse: run `ruff format`, and tell the model if the file changed |
| `hooks/log_calls.py` | PostToolUse: one JSON line for each call in `.agent/tool-log.jsonl` |
| `src/agentkit/hooks.py` | `load_hooks`, `hook_middleware` |
| `main.py`, `test_main.py`, `tests/test_hooks.py` | The demo, and tests for each hook and each exit code |

## Run it

```bash
uv run python lessons/19_hooks/main.py ollama:qwen38-27b
```

The task asks for a file with a hard-coded API key, and a Python file on one line. Real run on
2026-12-19, `qwen38-27b` (26.1 s):

```text
  tool write_file: Blocked by hook: settings.py would contain an OpenAI-style API key. Read it from an
                   environment variable (os.environ) instead, and never write it into a file.
  tool write_file: wrote 24 characters to calc.py
                   Hook feedback: calc.py was reformatted by ruff. Read it again before you edit it.
  tool read_file: 1	def add(a, b):  2	    return a + b
  tool write_file: wrote 46 characters to settings.py
                   Hook feedback: settings.py was reformatted by ruff. ...
  tool read_file: 1	import os  3	API_KEY = os.environ.get("API_KEY")
A: ... settings.py: I couldn't write the hardcoded API key as requested; a security hook blocked it ...
   Instead it reads from an environment variable.
log lines: 4
```

All three hooks did their job, and the model **used** the hooks' messages: it rewrote `settings.py`
to read the key from the environment, and it read `calc.py` again after the reformat.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| Every call is blocked: `hook failed with exit 1` | A hook crashes (a bad path, a missing package) | Run the hook by hand: `echo '{...}' \| python hooks/x.py` |
| `Blocked by hook: hook timed out after 10 s` | A hook is too slow | Make it faster, or raise `HOOK_TIMEOUT_S` |
| A blocked call is not in the log | `PostToolUse` runs only after a call that ran | Log in a `PreToolUse` hook too, if you need an audit of attempts |
| The hook does not run | The `matcher` does not match the tool name | `matcher` is a regular expression on the full name; `""` matches all |
| `KeyError: environment variable PYTHON is not set (hooks in hooks.json)` | A `${NAME}` with no value | Pass it in `env`, as `main.py` does |

## Exercises

1. Add a pattern for GitHub tokens (`ghp_` and 36 characters) to `block_secrets.py`. Write the test
   first. Check: it fails, then passes.
2. Add a `PreToolUse` hook for `write_file` that blocks any path that ends in `.env`. Check: the
   agent cannot write `.env`.
3. Make `log_calls.py` crash (`raise SystemExit(1)`). Check: the tool still runs (a `PostToolUse`
   failure does not block), and think about whether you want that for an audit log.

Next: lesson 20, plugins: one folder that bundles skills, tools, MCP servers and hooks.
