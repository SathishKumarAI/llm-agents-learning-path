# `apps/web/api/agent_web/checks.py`

## What this file does
It has the request bodies (`NewMessage`, `Resume`) and every check that FastAPI runs before a
route: the owner of the thread (`own_thread`), the user's rate (`turn_budget`), the thread state
(`idle_thread`, `paused_thread`) and the agent for the chosen model.

## Why it exists
A route that streams events has sent `200 OK` when its body runs. So each check must be a
dependency, which runs first. Lesson 37 added two checks, and `app.py` passed 300 lines. The
checks moved here; the routes stay in `app.py`.

## How to think about it
For `POST /threads/{id}/messages`, FastAPI runs, in this order:

1. Parse the JSON body (`NewMessage`). A too-long text is a 422.
2. `current_user`: no token, a 401.
3. `own_thread`: not your thread, a 404.
4. `turn_budget`: too fast, a 429.
5. `idle_thread`: the thread waits for an approval, a 409.
6. `message_agent`: an unknown model, a 422.

Only then does the stream start. Route-level `dependencies=[...]` run before the parameter
dependencies, so the owner check is always before the thread is read.

## Block by block

### Block 1: 404, not 403, for another user's thread

```python
async def own_thread(thread_id: str, request: Request, user: SignedIn) -> str:
    """404 for a thread of another user, the same as for no thread. A 403 would tell a caller
    that the ID exists. Every route with {thread_id} depends on this (a test checks it)."""
    if await request.app.state.accounts.owner(thread_id) != user.id:
        raise HTTPException(404, "No such thread.")
    return thread_id
```

- **What:** a thread with no owner and a thread of another user get the same answer.
- **Why 404:** a 403 says "it exists, but not for you". That leaks which IDs are real. GitHub
  does the same for a private repo.
- **Why a thread must come from `POST /threads`:** that route saves the owner. An ID that no one
  made has no owner, so it is a 404 too. A caller cannot claim an ID by a first message.
- **Test:** `test_every_route_needs_a_login_and_every_thread_route_checks_the_owner` walks every
  route. A new route with no owner check fails it.

### Block 2: the rate, after the owner

```python
OWNED = [Depends(own_thread)]
COSTS = [Depends(own_thread), Depends(turn_budget)]  # the owner check first: a 404 costs nothing
```

- **What:** read routes use `OWNED`. Routes that cost model or embedding time use `COSTS`.
- **Why reads are free:** opening a chat makes three reads. A limit on them would hit a person
  who only clicks around.

### Block 3: a model from the server's list only (lesson 35)

```python
models: list[str] = request.app.state.models
name = name or models[0]
if name not in models:
    raise HTTPException(422, f"Unknown model {name!r}. Pick one from GET /models.")
```

- **What:** no `model` means the first name of `WEB_MODELS`. Another name is a 422.
- **`Picked` (lesson 39):** the dependency gives the name, the agent and the user's browser. The
  route needs the name for the cost in the `done` event and the metric labels, and the browser
  for the live view.
- **One browser for each user (issue #49):** the first turn of a user makes their `WebTools`
  with a new `LiveBrowser`, and their agent for each model. Before, all users had one page: B saw
  A's page and could click on it. Each turn also stops other users' idle browsers
  (`WEB_BROWSER_IDLE_S`), in a thread, because a stop can take 0.1 s.
- **Why a list from the server:** the browser is not trusted. If it can send any name, it can
  make the server load any model, or call a paid provider.

### Block 4: the thread state (lesson 34)

```python
async def idle_thread(thread_id: str, request: Request) -> set[str]:
    state = await thread_state(request, thread_id)
    if state.interrupts:
        raise HTTPException(409, "This thread waits for an approval. POST to its /resume first.")
    return _ids(state)
```

- **What:** a new message to a paused thread is a 409. `paused_thread` is the mirror.
- **Why return the message IDs:** they become `seen` for `turn_events`. On resume, the approval
  middleware sends the paused `AIMessage` again. A new request has no memory, so the IDs come
  from the saved thread.

### Block 5: the size of a message (lesson 37)

```python
class NewMessage(BaseModel):
    text: str = Field(min_length=1, max_length=config.MESSAGE_MAX_CHARS)
```

- **What:** more than 8,000 characters is a 422 with the field name.
- **Why both this and the body limit:** the body limit (`limits.py`) stops a big body unread.
  This one gives a clear error for a long message in a small enough body.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `404 No such thread.` for `t1` | A made-up thread ID | `POST /threads` first, then use its `id` |
| `409` on a new message | The thread waits for an approval | `POST /resume`, or read `GET /pending` |
| `422` with `string_too_long` | The message is over `MESSAGE_MAX_CHARS` | Send a shorter message |

## Try it
1. Remove `dependencies=OWNED` from `GET /threads/{thread_id}/pending` in `app.py`. Run
   `uv run pytest apps/web/api/tests/test_auth.py`. Check: two tests fail, and one says
   `At index 1 diff: 200 != 404`. Put it back.
