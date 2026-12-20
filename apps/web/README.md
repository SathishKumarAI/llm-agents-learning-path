# `apps/web`: the web app

The agent behind an HTTP API, built on `agentkit`. The browser UI comes in lesson 35.

```bash
uv run agent-web                 # http://127.0.0.1:8000, history in memory
uv run agent-web --port 8634     # another port
```

Set `DATABASE_URL` in `.env` to keep the chats in Postgres. Set `WEB_FILES_ROOT` to the folder
that the agent can read.

## Change -> file

See [`api/agent_web/README.md`](api/agent_web/README.md).

## Lessons that build it

| Lesson | Adds |
|---|---|
| 34 | FastAPI, server-sent events, approvals over HTTP, threads in Postgres |
