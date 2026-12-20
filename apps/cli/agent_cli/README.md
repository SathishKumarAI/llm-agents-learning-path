# `apps/cli/agent_cli`

The terminal agent's code. How to run it: [`../README.md`](../README.md).

## Change -> file

| Change | File |
|---|---|
| Colours, spaces, borders | `app.tcss` |
| How a message, a reply, a tool panel or the approval modal looks | `widgets.py` |
| Layout, a turn and its approvals, the `agent` command, the tools | `app.py` |
| How LangGraph's stream becomes UI events | `../../../src/agentkit/events.py` |
| Saved allow rules (`.agent/settings.json`) | `settings.py` |
| A slash command (`/help`, `/model`, `/plan`, ...) | `commands.py` |
| How `AGENTS.md` joins the system prompt | `context.py` |
| Skills, plugins, MCP servers, the browser: what is loaded | `extensions.py` |
| Saved conversations, `/resume`, drawing an old thread | `sessions.py` |
| Which tool calls ask, run or are refused | `../../../src/agentkit/permissions.py` |
| Tests (headless, scripted model) | `../tests/` |

Imports point down: `app.py` -> `widgets.py`, `settings.py` -> `agentkit`.

