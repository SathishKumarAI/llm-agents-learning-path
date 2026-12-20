# `apps/web/api/tests/test_api.py`

## What this file does
It runs the real web API in process, with the real web agent and a scripted model. It checks
the SSE events, the approval and the resume, the 409 and 422 checks, the thread list, the
`error` event, the model picker, and `GET /pending` (lesson 36).

## Why it exists
The SSE stream is the contract with the website. These tests pin its shape with no network, no
model and no database.

## How to think about it
`TestClient` used as `with` runs the app's lifespan, so the checkpointer and the agent exist.
`httpx.ASGITransport` does not run the lifespan, so it is not used here. The history is in
memory (`""` as the database URL). The embeddings are LangChain's `DeterministicFakeEmbedding`,
so no test calls Ollama. The factory gets `(saver, web, name)`: `web` is the shared file store and
browser of lesson 36.

## Block by block

### Block 1: read the stream

```python
lines = response.text.splitlines()
names = [line.removeprefix("event: ") for line in lines if line.startswith("event: ")]
data = [json.loads(line.removeprefix("data: ")) for line in lines if line.startswith("data: ")]
assert names == [d["type"] for d in data]
```

- **What:** each `event:` line must name the same type as its `data:` JSON.

### Block 2: a resume in a new request

```python
assert kinds(second) == ["tool_result", "text", "done"]
```

- **What:** the resume stream has no second `tool_call`.
- **Why:** this is the HTTP form of the lesson 30 bug. Measured: without the saved IDs as
  `seen`, this assert failed.

### Block 3: a model that is down

```python
class Down(ToolCallingFake):
    def _generate(self, *args, **kwargs):
        raise ConnectionError("model server is down")
```

- **What:** the stream is one `error` event, not a cut connection.

### Block 4: the model picker (lesson 35)

```python
with signed_in(create_app(factory, "", ["fake:a", "fake:b"], FAKE_EMBEDDINGS)) as c:
    t1 = thread(c)
    assert c.get("/models").json() == ["fake:a", "fake:b"]
```

- **What:** `GET /models` gives the server's list. A message with `"model": "fake:b"` gets the
  answer of that model. A name that is not in the list is a 422.
- **Why the factory writes each name in `made`:** it proves that the app makes one agent for each
  model, at its first use, and not one for each message.

### Block 5: the pending approval (lesson 36)

```python
c.post(f"/threads/{t1}/messages", json={"text": "write a.txt"})
asked = c.get(f"/threads/{t1}/pending").json()["requests"]  # a new request, as after reload
```

- **What:** after a pause, a new request reads the paused call. After the resume, the list is
  empty.
- **Why:** this is the route that the page calls after a reload, so the approval card comes back.

### Block: signed in, and real threads (lesson 37)

```python
def signed_in(app) -> TestClient:
    """A client that is signed in as ADA, so a test can focus on its own job."""
    app.dependency_overrides[current_user] = lambda: ADA
    return TestClient(app)
```

- **What:** every route needs a login since lesson 37. This test file is not about the login, so
  it replaces `current_user` with a fixed user. `test_auth.py` tests the real login.
- **Why `dependency_overrides`:** it is FastAPI's own way to swap a dependency in a test. The
  owner check (`own_thread`) still runs for real, with ADA as the user.
- **`thread(c)`:** a thread ID must come from `POST /threads` now. A made-up ID like `t1` is a 404,
  because no one owns it.

## Try it
1. Remove `Depends(idle_thread)` from `post_message`. Run `uv run pytest apps/web`. Check: the
   409 test fails.
