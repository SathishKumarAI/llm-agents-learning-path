# Lesson 34: the web app, part 1: the API

## Goal

At the end of this lesson, you can:

1. Stream one agent turn over HTTP as server-sent events (SSE).
2. Pause a turn for an approval, and resume it in a second request.
3. Keep the chat history in Postgres, and list, read and delete threads.
4. Test all of it with a scripted model and no database.

## Concept

The terminal agent (lessons 29 and 30) runs a turn in one loop: stream, ask, resume. Over HTTP,
the pause ends the first response. The checkpointer holds the paused run until the second
request comes.

```mermaid
sequenceDiagram
  participant B as browser or curl
  participant A as FastAPI (agent_web)
  participant G as agent (LangGraph)
  participant P as Postgres
  B->>A: POST /threads/{id}/messages {"text"}
  A->>G: turn_events(text)
  G->>P: save each step
  A-->>B: event: tool_call, event: approval, event: done
  Note over B: the person says yes
  B->>A: POST /threads/{id}/resume {"decisions": [approve]}
  A->>P: read the thread (409 if nothing is paused)
  A->>G: turn_events(Command(resume=...), seen=saved IDs)
  A-->>B: event: tool_result, event: text ..., event: done
```

The events are the same five classes that the CLI uses. They moved from `apps/cli` into
`agentkit/events.py`, because now two apps use them.

| SSE `event` | `data` |
|---|---|
| `text` | `{"type": "text", "text": "..."}`, one for each token |
| `tool_call` | `{"type": "tool_call", "id", "name", "args"}` |
| `tool_result` | `{"type": "tool_result", "id", "content", "error"}` |
| `approval` | `{"type": "approval", "requests": [{"name", "args", "description"}]}` |
| `done` | `{"type": "done", "input_tokens", "output_tokens"}` |
| `error` | `{"type": "error", "message"}` |

`docs/STACK.md` names AG-UI for agent to UI events. This lesson keeps the repo's own five
events, so both apps share one mapping. A change to AG-UI later changes one file, `sse.py`.

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/events.py` | Moved from `apps/cli/agent_cli/events.py`. The CLI imports it from here |
| `apps/web/api/agent_web/app.py` | The routes, the 409 and 422 checks, the lifespan, `agent-web` |
| `apps/web/api/agent_web/sse.py` | An event to SSE; an exception to an `error` event |
| `apps/web/api/agent_web/agent.py` | File tools on `WEB_FILES_ROOT`, the calculator, writes ask |
| `apps/web/api/agent_web/store.py` | `AsyncPostgresSaver` when `DATABASE_URL` is set, else `InMemorySaver` |
| `apps/web/api/agent_web/threads.py` | The thread list with titles, a message as JSON |
| `apps/web/api/tests/test_api.py` | 8 tests: stream, approve, reject, 409, 422, threads, error |
| `apps/web/api/tests/test_postgres.py` | 1 test against a real Postgres, skipped with no `DATABASE_URL` |
| `src/agentkit/config.py` | `DATABASE_URL`, `WEB_FILES_ROOT`, `WEB_HOST`, `WEB_PORT`, `THREAD_TITLE_CHARS` |

New packages: `fastapi` 0.168.3 (it has SSE built in: `fastapi.sse`), `uvicorn` 0.58.0,
`langgraph-checkpoint-postgres` 3.3.0, `psycopg[binary]` 3.3.10.

## Run it

Start a Postgres (Docker), then the API:

```bash
docker run -d --name lesson34-pg -e POSTGRES_USER=agent -e POSTGRES_PASSWORD=lesson34 \
  -e POSTGRES_DB=agent -p 127.0.0.1:55434:5432 postgres:17-alpine
export DATABASE_URL=postgresql://agent:lesson34@127.0.0.1:55434/agent
export LLM_MODEL=ollama:qwen38-27b WEB_FILES_ROOT=path/to/a/folder
uv run agent-web --port 8634
```

The same with uvicorn's own command. On Windows with Postgres, `--loop` is necessary:

```bash
uv run uvicorn agent_web.app:create_app --factory --port 8634 --loop asyncio:SelectorEventLoop
```

Then, in a second terminal:

```bash
curl -s -X POST localhost:8634/threads                       # {"id": "8ec1a01c..."}
curl -sN -X POST localhost:8634/threads/<id>/messages \
  -H 'content-type: application/json' \
  -d '{"text": "Read notes.txt. How many cookies in total? Use the calculator."}'
```

Real runs on 2026-12-19, Windows 11, `qwen38-27b` on Ollama, Postgres 17 in Docker. The folder
had `notes.txt`: "Bring 3 boxes of 12 cookies."

| Request | Events | Time |
|---|---|---|
| The question above | `tool_call` read_file, `tool_result`, `tool_call` calculator `3 * 12`, `tool_result` `36`, 12 `text`, `done` (2561 in, 146 out) | 4.48 s (headers after 0.24 s) |
| "Write that number to answer.txt." | `tool_call` write_file, `approval`, `done` (943 in, 58 out). No file yet | 2.06 s |
| A second message while paused | `409` | |
| `POST /resume` `{"decisions": [{"type": "approve"}]}` | `tool_result` "wrote 2 characters to answer.txt", 10 `text`, `done` (1008 in, 43 out). No second `tool_call` | 1.28 s |
| Restart the server, `GET /threads` | the same thread, title "Read notes.txt. How many cookies in total? Use the calcul..." | |
| `LLM_MODEL=ollama:no-such-model`, one message | one `error` event | 0.53 s |

The first stream, as the server sent it (the text events cut short):

```text
event: tool_call
data: {"type": "tool_call", "id": "a43a04c1-a6f7-4d4c-9819-ba265f875fb8", "name": "read_file", "args": {"path": "notes.txt"}}

event: tool_result
data: {"type": "tool_result", "id": "a43a04c1-a6f7-4d4c-9819-ba265f875fb8", "content": "1\tTeam lunch is on Friday at 12:30.\n2\tBring 3 boxes of 12 cookies.", "error": false}

event: tool_call
data: {"type": "tool_call", "id": "16d1ce77-43ce-46e8-8a1f-722d0c0d5c1f", "name": "calculator", "args": {"expression": "3 * 12"}}

event: tool_result
data: {"type": "tool_result", "id": "16d1ce77-43ce-46e8-8a1f-722d0c0d5c1f", "content": "36", "error": false}

event: text
data: {"type": "text", "text": "3"}

event: text
data: {"type": "text", "text": "6"}
...
event: done
data: {"type": "done", "input_tokens": 2561, "output_tokens": 146}
```

The reply text: "36 cookies total (3 boxes × 12)."

### What the first runs found

| Found | Fix |
|---|---|
| The CLI kept `seen` in memory across its resume loop. Over HTTP, the resume is a new request, so it showed the paused `tool_call` again | `seen` is the IDs of the messages in the saved thread. Measured: with an empty set, the resume test failed |
| A 409 raised in a route that yields events comes after `200 OK` | The checks are FastAPI dependencies. They run before the stream starts |
| psycopg refused Windows' default event loop | `agent-web` gives uvicorn `loop="asyncio:SelectorEventLoop"` |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `psycopg.InterfaceError: Psycopg cannot use the 'ProactorEventLoop' to run in async mode.` | Windows, `uv run uvicorn agent_web.app:create_app --factory` with Postgres | Add `--loop asyncio:SelectorEventLoop`, or use `uv run agent-web` |
| `{"type": "error", "message": "model 'no-such-model' not found (status code: 404)"}` | `LLM_MODEL` names a model that Ollama does not have | Run `ollama list`, and set `LLM_MODEL` to one of them |
| `{"detail": "This thread waits for an approval. POST to its /resume first."}` (409) | A new message to a paused thread | Resume first: approve or reject |
| A new thread is not in `GET /threads` | `POST /threads` saves nothing | Expected: a thread is saved from its first message on |
| The text arrives all at once | A proxy buffers `text/event-stream` | Turn off buffering in the proxy |

## Exercises

1. Add `GET /threads/{id}/pending`, which gives the paused requests from `state.interrupts`, so a
   page can show the question again after a reload. Write the test first.
2. Use an `AsyncConnectionPool` in `store.py`. Send 3 turns at once with `asyncio.gather`. Check
   the total time against one connection.
3. Add an `id:` to each SSE event. Read the `Last-Event-ID` header on a reconnect. What must the
   server keep to send only the missed events?

Next: lesson 35, the React chat UI on this API.
