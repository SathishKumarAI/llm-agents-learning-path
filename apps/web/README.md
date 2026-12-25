# `apps/web`: the web app

The agent behind an HTTP API, built on `agentkit`, and a chat page for it.

```bash
uv run agent-web                 # http://127.0.0.1:8000, history in memory
uv run agent-web --port 8634     # another port
```

Set `JWT_SECRET` in `.env` first: the API does not start without it (lesson 37). Set
`DATABASE_URL` in `.env` to keep the chats and the users in Postgres. Set `WEB_FILES_ROOT` to the folder
that holds the agent's files: each user's agent reads and writes only `WEB_FILES_ROOT/<user ID>`. Set `WEB_MODELS` to more models for the page's model picker. Set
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
| 37 | Login with JWT, users and thread owners, 404 for another user's thread, rate and size limits, CORS, the login page |
| 39 | JSON logs with request IDs, Prometheus metrics, the cost of each turn from a dated price table |
