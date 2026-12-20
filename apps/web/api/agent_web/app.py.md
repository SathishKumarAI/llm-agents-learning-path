# `apps/web/api/agent_web/app.py`

## What this file does
`create_app()` builds the FastAPI app: the routes, one checkpointer for the app's lifetime, and
one agent for each model that the UI picks. `main()` is the `agent-web` command: it starts uvicorn.

## Why it exists
The website (lesson 35) needs an HTTP API. This file is that API. Every route is a few lines,
because the real work is in `agentkit` and in the files beside this one.

## How to think about it
A chat is a thread. A turn is one POST that answers with a stream of events. A pause is an
`approval` event at the end of a stream. The answer to it is a second POST, to `/resume`.

| Route | Does |
|---|---|
| `GET /healthz` | `{"status": "ok", "history": "memory" or "postgres"}` |
| `GET /models` | `["ollama:qwen38-27b", ...]`: the names that the UI's picker offers (lesson 35) |
| `POST /threads` | a new thread ID (201) |
| `GET /threads` | `[{"id", "title", "updated"}]`, newest first |
| `GET /threads/{id}/messages` | the saved messages |
| `DELETE /threads/{id}` | removes the thread's history (204) |
| `POST /threads/{id}/messages` `{"text", "model"?}` | one turn, as server-sent events |
| `POST /threads/{id}/resume` `{"decisions", "model"?}` | the rest of a paused turn, as server-sent events |
| `GET /threads/{id}/pending` | `{"requests": [...]}`: the calls that wait for a yes (lesson 36). Empty if none |
| `GET /threads/{id}/files` | `[{"name", "chunks", "chars"}]`: the files attached to the thread (lesson 36) |
| `POST /threads/{id}/files` | one file in the form field `file` (201), or 409, 411, 413, 415, 422, 502 |

The CLI asks and resumes in one loop, in one process. HTTP has no such loop: the pause ends the
first response. The checkpointer holds the paused run between the two requests.

## Block by block

### Block 1: the app's lifetime

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    live = LiveBrowser(browser_sites)  # Chromium starts at the first browser call, not here
    app.state.web = WebTools(ThreadFiles(embeddings or get_embeddings()), live)
    try:
        async with open_checkpointer(database_url) as saver:  # one for the app's lifetime
            app.state.saver = saver
            # This one also reads the state of any thread.
            app.state.agent = agent_factory(saver, app.state.web, models[0])
            app.state.agents = {models[0]: app.state.agent}
            yield
    finally:
        await asyncio.to_thread(live.close)  # stops Chromium if it started
```

- **What:** the database connection opens when the server starts and closes when it stops. The
  file store and the browser (lesson 36) live as long as the app. The browser closes last.
- **Why `embeddings` and `browser_sites` are parameters:** tests pass fake embeddings and the
  practice site. The defaults are `EMBED_MODEL` and `WEB_BROWSER_SITES`.
- **Why `agent_factory`:** tests give a factory with a scripted model. The default is
  `make_agent`, the real web agent. A FastAPI dependency override was the other option. A
  parameter is simpler to read.
- **Why the factory takes a model name (lesson 35):** the UI's picker sends a name with each
  message. `_agent_for` makes the agent for that name once, then keeps it in `app.state.agents`.
- **How to think:** open slow things once, not once for each request.

### Block 1b: a model from the server's list only

```python
models = request.app.state.models
name = name or models[0]
if name not in models:
    raise HTTPException(422, f"Unknown model {name!r}. Pick one from GET /models.")
```

- **What:** no `model` in the body means the first name of `WEB_MODELS`. A name that is not in
  the list is a 422, before the stream starts.
- **Why a list from the server:** the browser is not trusted. If it can send any name, it can make
  the server load any model, or call a paid provider.
- **Why all agents share one checkpointer:** a thread is the same history for each model. The
  person can change the model between two messages of one chat.
- **Other option, not used:** one agent with a dynamic model (middleware that changes the model
  for each call). It hides the choice in the run's context. A dict of agents is easier to read.

### Block 2: the checks run before the stream

```python
async def idle_thread(thread_id: str, request: Request) -> set[str]:
    state = await _state(request, thread_id)
    if state.interrupts:
        raise HTTPException(409, "This thread waits for an approval. POST to its /resume first.")
    return _ids(state)
```

- **What:** a new message to a paused thread is a 409. `paused_thread` is the mirror: a resume
  with nothing paused is a 409, and the wrong number of decisions is a 422.
- **Why a dependency:** FastAPI runs dependencies before it calls the route. A route that yields
  events has already sent `200 OK` when it runs. An `HTTPException` there is too late.
- **Why return the message IDs:** they become `seen` for `turn_events`. On resume, the approval
  middleware sends the paused `AIMessage` again. The CLI kept `seen` in memory across its loop.
  Here, a new request has no memory, so the IDs come from the saved thread.
- **Measured:** with `return set()` in `_ids`, the resume test failed. The resume stream started
  with a second `tool_call` for the same call.

### Block 3: a turn and a resume

```python
@app.post("/threads/{thread_id}/messages", response_class=EventSourceResponse)
async def post_message(
    thread_id: str,
    body: NewMessage,
    request: Request,
    seen: Annotated[set[str], Depends(idle_thread)],
    agent: Annotated[Any, Depends(message_agent)],
) -> AsyncIterator[ServerSentEvent]:
    async for event in sse_turn(agent, body.text, thread_id, seen, request.app.state.web.live):
        yield event
```

- **What:** `response_class=EventSourceResponse` tells FastAPI to send each yielded event as SSE.
- **Why `Annotated[..., Depends(...)]`:** FastAPI's own form. Ruff's B008 rule refuses a call in
  a default value.
- **Why POST and not GET:** the question can be long, and it changes the thread. The browser's
  `EventSource` sends only GET, so the page reads the stream with `fetch`.
- **The resume:** the same shape, with `Command(resume={"decisions": [...]})` as the request. A
  reject with no message tells the model "The person said no to this call.", as the CLI does.

### Block 3b: the pending approval (lesson 36)

```python
state = await _state(request, thread_id)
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
| Two tabs post to one thread at once | No lock for each thread | Do not do that yet. The UI sends one turn at a time |

## Try it
1. Remove the `Content-Length` check of the upload. Run
   `uv run pytest apps/web/api/tests/test_files.py`. Check: the big-body test still gets a 413, but
   only after the whole body was read. Put the check back.
2. Add `DELETE /threads/{id}/files/{name}`. Check: a test that the file is not in the list and
   that `search_files` does not find it.
