# `apps/web/api/agent_web/app.py`

## What this file does
`create_app()` builds the FastAPI app: the routes, the middleware (body size, CORS) and the login
routes. It keeps one checkpointer for the app's lifetime, and one agent for each model.
`main()` is the `agent-web` command: it starts uvicorn. The checks before a route (owner, rate,
thread state) are in `checks.py` since lesson 37.

## Why it exists
The website (lesson 35) needs an HTTP API. This file is that API. Every route is a few lines,
because the real work is in `agentkit` and in the files beside this one.

## How to think about it
A chat is a thread. A turn is one POST that answers with a stream of events. A pause is an
`approval` event at the end of a stream. The answer to it is a second POST, to `/resume`.

| Route | Does |
|---|---|
| `GET /metrics` | Prometheus text. Off (404) with no `METRICS_TOKEN`; else 401 without `Bearer <METRICS_TOKEN>` (lesson 39) |
| `GET /healthz` | `{"status": "ok", "history": "memory" or "postgres"}`. No login |
| `POST /auth/register`, `POST /auth/login` | a new user (201, 403, 409); a token (200, 401). No login (lesson 37, `auth.py`) |
| `GET /models` | `["ollama:qwen38-27b", ...]`: the names that the UI's picker offers (lesson 35) |
| `POST /threads` | a new thread ID (201), owned by the user from now on |
| `GET /threads` | `[{"id", "title", "updated"}]`, the user's own threads, newest first |
| `GET /threads/{id}/messages` | the saved messages |
| `DELETE /threads/{id}` | removes the thread's history (204) |
| `POST /threads/{id}/messages` `{"text", "model"?}` | one turn, as server-sent events |
| `POST /threads/{id}/resume` `{"decisions", "model"?}` | the rest of a paused turn, as server-sent events |
| `GET /threads/{id}/pending` | `{"requests": [...]}`: the calls that wait for a yes (lesson 36). Empty if none |
| `GET /threads/{id}/files` | `[{"name", "chunks", "chars"}]`: the files attached to the thread (lesson 36) |
| `POST /threads/{id}/files` | one file in the form field `file` (201), or 409, 411, 413, 415, 422, 502 |

Every route but `/healthz`, `/auth/*` and `/metrics` needs `Authorization: Bearer <token>` (401 if not). Every
route with `{id}` gives 404 for a thread of another user (lesson 37). `test_auth.py` checks both
rules for each route.

The CLI asks and resumes in one loop, in one process. HTTP has no such loop: the pause ends the
first response. The checkpointer holds the paused run between the two requests.

## Block by block

### Block 1: the app's lifetime

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    enable_tracing()  # lesson 27: MLflow traces of each run, only when TRACING_URI is set
    # The file store is shared (each thread has its own files). The browser is per user
    # (checks.py, issue #49); this one has no sites, for the agent that only reads state.
    app.state.web = WebTools(ThreadFiles(embeddings or get_embeddings()), LiveBrowser([]))
    app.state.webs = {}  # user ID -> that user's WebTools
    try:
        async with open_checkpointer(database_url) as saver:  # one for the app's lifetime
            app.state.saver = saver
            app.state.accounts = accounts_for(saver)
            await app.state.accounts.setup()
            # This one only reads the state of a thread. Turns use the user's own agent.
            app.state.agent = agent_factory(saver, app.state.web, models[0])
            app.state.agents = {}  # (user ID, model) -> agent
            yield
    finally:
        for web in [app.state.web, *app.state.webs.values()]:
            await asyncio.to_thread(web.live.close)  # stops Chromium if it started
```

- **What:** the database connection opens when the server starts and closes when it stops. The
  file store (lesson 36) lives as long as the app. Each user's browser closes last.
- **Why `embeddings` and `browser_sites` are parameters:** tests pass fake embeddings and the
  practice site. The defaults are `EMBED_MODEL` and `WEB_BROWSER_SITES`.
- **Why `agent_factory`:** tests give a factory with a scripted model. The default is
  `make_agent`, the real web agent. A FastAPI dependency override was the other option. A
  parameter is simpler to read.
- **Why the factory takes a model name (lesson 35):** the UI's picker sends a name with each
  message. `_agent_for` (in `checks.py`) makes the agent for each user and name once, then keeps
  it in `app.state.agents`. Each user has their own browser (issue #49), so the agent is per user.
- **Why the accounts open here (lesson 37):** they use the checkpointer's place. Postgres history
  gives Postgres users; memory history gives memory users. A user and their threads go together.
- **Tracing (lesson 39):** `enable_tracing()` does nothing when `TRACING_URI` is empty. When it
  is set, MLflow records each model and tool call of each run (lesson 27).
- **How to think:** open slow things once, not once for each request.

### Block 2: the secret, the limits, the middleware (lesson 37)

```python
tokens = Tokens(config.JWT_SECRET if jwt_secret is None else jwt_secret)
```

- **What:** the token signer is made before the app. A missing or short `JWT_SECRET` raises
  `ValueError` here, so `uv run agent-web` stops at once with the fix in the message.
- **Why read `config.JWT_SECRET` at call time:** a default argument is read once, at import. The
  tests set the secret with `monkeypatch` (`conftest.py`), after the import.

```python
upload_limit = config.UPLOAD_MAX_BYTES + config.UPLOAD_FORM_OVERHEAD
app.add_middleware(
    BodyLimit,
    limit_for=lambda path: (
        upload_limit if path.endswith("/files") else config.WEB_MAX_BODY_BYTES
    ),
)
if cors_origins:  # added last, so it is outermost: a 413 or a 429 also has the CORS headers
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["authorization", "content-type", config.REQUEST_ID_HEADER],
        expose_headers=[config.REQUEST_ID_HEADER],
    )
# Last, so outermost: every response gets X-Request-ID, and a 413 or 429 is logged too.
app.add_middleware(RequestLog, on_done=app.state.metrics.request_done)
```

- **What:** a body over its limit is a 413 before FastAPI reads it. CORS is on only when
  `WEB_CORS_ORIGINS` names an origin.
- **Why a middleware for the size:** FastAPI reads and parses a JSON body before any dependency
  runs. A dependency would see the size too late.
- **Why no CORS by default:** the page and the API have one origin (the Vite proxy, nginx). With
  no CORS middleware, a browser on another site cannot read any answer.
- **Why `allow_headers` names `authorization`:** the page sends the token in that header. A
  cross-site request with it needs the server's yes in the preflight.
- **Why `RequestLog` is last (lesson 39):** the last middleware added is the outermost. So it
  times and logs every request, also one that `BodyLimit` refused.
- **Why no `allow_credentials`:** the token is in a header, not a cookie. Credentials mode is for
  cookies, and it is a bigger risk.

### Block 3: a turn and a resume

```python
@app.post(
    "/threads/{thread_id}/messages", response_class=EventSourceResponse, dependencies=COSTS
)
async def post_message(
    thread_id: str,
    body: NewMessage,
    request: Request,
    seen: Annotated[set[str], Depends(idle_thread)],
    picked: Annotated[Picked, Depends(message_agent)],
) -> AsyncIterator[ServerSentEvent]:
    state = request.app.state
    turn = sse_turn(
        picked.agent, body.text, thread_id, seen, state.web.live, picked.name,
        state.metrics.turn_done,
    )  # fmt: skip
```

- **What:** `response_class=EventSourceResponse` tells FastAPI to send each yielded event as SSE.
- **`picked` (lesson 39):** the model's name and its agent. The name gives the cost and the
  metric labels.
- **Why `dependencies=COSTS` (lesson 37):** the owner check, then one token from the user's
  bucket. Then `idle_thread` runs. All of them run before the stream starts, so a 404 or a 429
  is a real status code.
- **Why `Annotated[..., Depends(...)]`:** FastAPI's own form. Ruff's B008 rule refuses a call in
  a default value.
- **Why POST and not GET:** the question can be long, and it changes the thread. The browser's
  `EventSource` sends only GET, so the page reads the stream with `fetch`.
- **The resume:** the same shape, with `Command(resume={"decisions": [...]})` as the request. A
  reject with no message tells the model "The person said no to this call.", as the CLI does.

### Block 3b: the pending approval (lesson 36)

```python
state = await thread_state(request, thread_id)
asked = state.interrupts[0].value["action_requests"] if state.interrupts else []
return {"requests": asked}
```

- **What:** the calls that a paused thread waits for, the same data as the `approval` event.
- **Why:** lesson 35 found a bug. After a reload during an approval, the page did not know about
  the pause. The next message got "409: This thread waits for an approval". Now the page asks this
  route when it opens a thread, and shows the approval card again.
- **Other option, not used:** put the pause in `GET /messages`. That changes a response that the
  page and a test already read.

### Block 3c: the upload (lesson 36)

```python
try:
    size = int(request.headers.get("content-length", ""))
except ValueError:
    raise HTTPException(411, "Send the file with a Content-Length header.") from None
if size > config.UPLOAD_MAX_BYTES + config.UPLOAD_FORM_OVERHEAD:
    raise HTTPException(413, f"The limit is {config.UPLOAD_MAX_BYTES:,} bytes.")
form = await request.form(max_files=1, max_fields=1)
```

- **What:** the size check comes before the body is read. Then Starlette's form parser reads one
  file at most.
- **Why not an `UploadFile` parameter:** FastAPI reads and parses the whole body before the route
  runs. A 1 GB upload would reach the disk before any check.
- **Why `file.read(config.UPLOAD_MAX_BYTES + 1)`:** one byte more than the limit proves that the
  file is too large, with no need to read the rest.
- **Why `python-multipart` is now a direct dependency:** Starlette needs it to parse a form. It
  came only through `mcp` and `mlflow` before.

### Block 4: the command

```python
uvicorn.run(
    "agent_web.app:create_app",
    factory=True,
    host=config.WEB_HOST,
    port=args.port,
    # psycopg's async mode cannot use Windows' default ProactorEventLoop. This one works on all.
    loop="asyncio:SelectorEventLoop",
    access_log=False,  # logs.py writes one JSON line for each request instead
)
```

- **What:** `uv run agent-web --port 8634` starts the server on `127.0.0.1`.
- **Why `loop`:** uvicorn 0.58 uses `ProactorEventLoop` on Windows. psycopg's async mode refuses
  it. uvicorn accepts any loop factory as `module:name`, so we give it the selector loop.
- **Why `factory=True`:** uvicorn calls `create_app()` at start. No app object is made at import.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `409` on `POST /messages` | The thread waits for an approval | Send `POST /resume` first. The page reads `GET /pending` to show the card |
| `422 Unknown model 'x'. Pick one from GET /models.` | The body names a model that is not in `WEB_MODELS` | Add it to `WEB_MODELS` in `.env`, then restart |
| `422 Send 1 decisions, one for each paused call.` | Too many or too few decisions | One decision for each item of `approval.requests` |
| `psycopg.InterfaceError: Psycopg cannot use the 'ProactorEventLoop' ...` | `uv run uvicorn ...` on Windows with Postgres | Add `--loop asyncio:SelectorEventLoop`, or use `uv run agent-web` |
| `401 Log in first.` on every route | No `Authorization: Bearer` header | `POST /auth/login`, then send its `access_token` |
| `404 No such thread.` for a thread you just made | You made it as another user, or with another server (memory accounts are lost on restart) | Log in as its owner; with no Postgres, make a new thread |
| `ValueError: Set JWT_SECRET to 32 bytes or more.` at start | `JWT_SECRET` is empty or short | Put a long random value in `.env` |
| Two tabs post to one thread at once | No lock for each thread | Do not do that yet. The UI sends one turn at a time |

## Try it
1. Remove the `Content-Length` check of the upload. Run
   `uv run pytest apps/web/api/tests/test_files.py`. Check: the big-body test still gets a 413, but
   only after the whole body was read. Put the check back.
2. Add `DELETE /threads/{id}/files/{name}`. Check: a test that the file is not in the list and
   that `search_files` does not find it.
