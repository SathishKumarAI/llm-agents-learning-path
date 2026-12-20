# `apps/web/api/agent_web`

The web API's code. How to run it: [`../../README.md`](../../README.md).

## Change -> file

| Change | File |
|---|---|
| A route, a request body, a 409 or 422 check, the `agent-web` command | `app.py` |
| The JSON of an event, the `error` event | `sse.py` |
| The web agent's tools and system prompt | `agent.py` |
| Postgres or memory, the database connection | `store.py` |
| The thread list, the title, a message as JSON | `threads.py` |
| How LangGraph's stream becomes events | `../../../../src/agentkit/events.py` |
| Which tool calls run, ask or are refused | `../../../../src/agentkit/permissions.py` |
| The models that the UI can pick (`GET /models`), a 422 for another name | `app.py` (`_agent_for`) |
| Settings: `DATABASE_URL`, `WEB_FILES_ROOT`, `WEB_MODELS`, host, port | `../../../../src/agentkit/config.py` |
| Tests (scripted model, no network) | `../tests/` |

Imports point down: `app.py` -> `sse.py`, `threads.py`, `store.py`, `agent.py` -> `agentkit`.
