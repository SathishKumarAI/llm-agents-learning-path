# Lesson 14: multi-agent

## Goal

At the end of this lesson, you can:

1. Wrap an agent as a tool, so another agent can give it a task (a **subagent**).
2. Build a supervisor that has no tools of its own, only subagents.
3. Say what a subagent sees (only its task) and what the supervisor sees (only the final answer).
4. Measure what a team of agents costs, and decide when it is worth it.

## Concept

Claude Code starts a subagent for a big search, and gets back a short report. The search's many
steps never enter the main conversation. This lesson builds the same pattern.

```mermaid
sequenceDiagram
  participant S as supervisor
  participant E as explorer (list, search, read)
  participant C as coder (read, edit)
  participant R as reviewer (run_tests, read)
  S->>E: task: "find the bug"
  Note over E: 4 tool calls, in its own history
  E-->>S: "shop/pricing.py line 3: ..."
  S->>C: task: "fix line 3 so the discount is applied once"
  C-->>S: "edited line 3"
  S->>R: task: "run the tests"
  R-->>S: "1 passed"
```

| | What it sees | Why |
|---|---|---|
| A subagent | Only the task text from the supervisor | It starts clean; no unrelated history |
| The supervisor | One tool result for each subagent call | The subagent's steps stay out of its context |
| Each subagent's tools | Only what its job needs | The explorer cannot edit. The coder cannot run commands |

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/subagents.py` | `make_subagent_tool(name, description, agent)` |
| `main.py` | The three subagents, the supervisor, a one-agent baseline, the token count |
| `test_main.py`, `tests/test_subagents.py` | What each side sees; the supervisor cannot edit files |

## Run it

```bash
uv run python lessons/14_multi_agent/main.py ollama:qwen38-27b
```

Real run on 2026-12-19, `qwen38-27b`, `temperature=0`. The same bug-fix task, two ways:

```text
--- single: 26.7 s ---
  read_file({'path': 'tests/test_pricing.py'})
  list_files({'pattern': '**/*.py'})
  read_file({'path': 'shop/pricing.py'})
  edit_file(...)
  run_tests({})
  lead agent: 4895 input tokens in total, largest call 1192
  test now: 1 passed
--- team: 44.1 s ---
  explorer({'task': 'Find the test file tests/test_pricing.py and the pricing code it tests ...'})
  coder({'task': 'In shop/pricing.py, fix the bug where the discount is applied twice ...'})
  reviewer({'task': 'Run the test suite for tests/test_pricing.py ...'})
  lead agent: 3713 input tokens in total, largest call 1209
  subagents: [2839, 2564, 1507] input tokens, largest call 900
  test now: 1 passed
```

| | One agent | Supervisor + 3 subagents |
|---|---|---|
| Fixed | yes | yes |
| Time | **26.7 s** | 44.1 s (1.65 times) |
| Input tokens, all agents | **4,895** | 10,623 (2.2 times) |
| Largest single call | 1,192 | 1,209 |

**On a small task, the team is worse.** Each subagent repeats work: it reads its own system prompt
and tool schemas, and it reads the files again. The supervisor also pays for each handoff. The
largest call is about the same, because the whole task fits in one small context.

**When a team pays.** When one agent's history would grow very large: a search through hundreds of
files, many test runs, long logs. Then each subagent's context starts empty and stays small, and
the lead agent sees only short reports. Claude Code uses subagents for exactly that, not for
every task. Rule: start with one agent. Add a subagent when you measure a context that is too big.

### Compared with `deepagents`

LangChain's `deepagents` (0.7.53) ships this pattern and more, in `create_deep_agent`:

| This lesson | `deepagents` |
|---|---|
| `make_subagent_tool` | `subagents=[...]` and a default general-purpose subagent |
| Our file tools on real disk | A file system middleware with pluggable backends and file permissions |
| Lesson 09 permissions | `interrupt_on=` (the same human-in-the-loop middleware) |
| Lessons 18 to 20 (skills, plugins) | `skills=`, `memory=` |

Use `deepagents` when you want all of that with no code of your own. This course builds each part
by hand first, so that you can read what `deepagents` does. It was not run in this lesson.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| The subagent does the wrong thing | The supervisor's task text was vague | Prompt the supervisor: "one clear task at a time" |
| The supervisor tries to edit a file | It has no such tool | It gets `edit_file is not a valid tool`; a test checks it |
| Costs grow with no better result | A team for a small task | Measure first, as above |
| A subagent's error is lost | Only the final answer comes back | Log the subagent's run (`on_done`), as `main.py` does |

## Exercises

1. Give the explorer a task that needs 10 files. Run single and team. Check: compare the largest
   call of each. The team's subagent context should now be the smaller one.
2. Remove the reviewer. Check: does the supervisor still confirm the tests? Read its answer.
3. Use `llama3.1:8b` for the subagents and `qwen38-27b` for the supervisor. Check: time and result.

Next: lesson 15, MCP: use tools from MCP servers.
