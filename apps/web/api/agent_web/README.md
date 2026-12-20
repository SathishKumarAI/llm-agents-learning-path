# `apps/web/api/agent_web`

The web API's code. How to run it: [`../../README.md`](../../README.md).

## Change -> file

| Change | File |
|---|---|
| A route, the middleware, the `agent-web` command | `app.py` |
| A request body, a check before a route: owner (404), rate (429), thread state (409, 422) | `checks.py` |
| Password hashes, tokens, `current_user`, `/auth/register`, `/auth/login` | `auth.py` |
| Where users and thread owners are stored (Postgres or memory) | `accounts.py` |
| The token bucket, the 429 text, the body size limit (413, 411) | `limits.py` |
| The JSON log format, the request ID, the request log line | `logs.py` |
| The Prometheus metrics, `GET /metrics` and its token | `metrics.py` |
| The `done` event's cost, the turn log line | `sse.py` |
| A price, its date and its source | `../../../../src/agentkit/config.py` (`PRICES`), `../../../../src/agentkit/costs.py` |
| The numbers: `JWT_*`, `TURN_*`, `LOGIN_*`, `WEB_MAX_BODY_BYTES`, `MESSAGE_MAX_CHARS`, `WEB_CORS_ORIGINS` | `../../../../src/agentkit/config.py` |
| The JSON of an event, the `error` event | `sse.py` |
| The web agent's tools and system prompt | `agent.py` |
| An upload rule (type, size, name), the store of each thread, `search_files` | `files.py` |
| The allowed sites, the risky-click question, the live view frame | `live.py` |
| The upload route, `GET /pending`, `GET /files` | `app.py` |
| The limits: `UPLOAD_*`, `WEB_BROWSER_SITES`, `BROWSER_VIEWPORT`, `SCREENSHOT_QUALITY` | `../../../../src/agentkit/config.py` |
| Postgres or memory, the database connection | `store.py` |
| The thread list, the title, a message as JSON | `threads.py` |
| How LangGraph's stream becomes events | `../../../../src/agentkit/events.py` |
| Which tool calls run, ask or are refused | `../../../../src/agentkit/permissions.py` |
| The models that the UI can pick (`GET /models`), a 422 for another name | `app.py`, `checks.py` (`_agent_for`) |
| Settings: `DATABASE_URL`, `WEB_FILES_ROOT`, `WEB_MODELS`, host, port | `../../../../src/agentkit/config.py` |
| Tests (scripted model, no network); the test JWT secret | `../tests/`, `../tests/conftest.py` |

Imports point down: `app.py` -> `checks.py` -> `auth.py` -> `limits.py`; `app.py` -> `accounts.py`,
`metrics.py`, `sse.py` -> `logs.py`; `threads.py`, `store.py`, `agent.py` -> `files.py`, `live.py`
-> `agentkit`.
