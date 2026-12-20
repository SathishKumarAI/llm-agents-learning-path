# `apps/cli`: the terminal agent

A coding agent in your terminal, like Claude Code, built on `agentkit`. Start it in a project folder:

```bash
uv run agent                      # the model from LLM_MODEL
uv run agent ollama:qwen38-27b
```

## Change -> file

| Change | File |
|---|---|
| Colours, spaces, borders | `agent_cli/app.tcss` |
| How a message, a reply or a tool panel looks | `agent_cli/widgets.py` |
| Layout, what happens on Enter, the `agent` command, the tools | `agent_cli/app.py` |
| How LangGraph's stream becomes UI events | `agent_cli/events.py` |
| Tests (headless, scripted model) | `tests/` |

Imports point down: `app.py` -> `widgets.py`, `events.py` -> `agentkit`.

## Lessons that build it

| Lesson | Adds |
|---|---|
| 29 | The REPL: input, streamed Markdown, a panel for each tool call, read-only tools |
