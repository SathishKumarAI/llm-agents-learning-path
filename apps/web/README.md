# `apps/web`: the web app

The agent behind an HTTP API, built on `agentkit`, and a chat page for it.

```bash
uv run agent-web                 # http://127.0.0.1:8000, history in memory
uv run agent-web --port 8634     # another port
```

Set `DATABASE_URL` in `.env` to keep the chats in Postgres. Set `WEB_FILES_ROOT` to the folder
that the agent can read. Set `WEB_MODELS` to more models for the page's model picker. Set
`WEB_BROWSER_SITES` to the sites that the agent's browser may open (empty = no browser).

The chat page: [`ui/README.md`](ui/README.md).

## Change -> file

The API: [`api/agent_web/README.md`](api/agent_web/README.md). The page:
[`ui/README.md`](ui/README.md).

## Lessons that build it

| Lesson | Adds |
|---|---|
| 34 | FastAPI, server-sent events, approvals over HTTP, threads in Postgres |
| 35 | The React chat page, `GET /models` and a `model` in each message |
| 36 | File upload into the chat's search, a browser with a live view, risky clicks through approvals, `GET /pending` |
