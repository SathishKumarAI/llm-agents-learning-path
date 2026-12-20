# `apps/web/api/tests/test_live.py`

## What this file does
It tests the web agent's browser through the real API, on the local practice site: a JPEG frame
after each action, a risky click that waits for Approve, a reject, a normal click with no
question, a site that is not allowed, and an agent with no browser tools.

## Why it exists
The risky-click rule now crosses two HTTP requests: the pause and the resume. A unit test of the
Browser cannot see that. These tests drive the same path as the page, with a scripted model.

## How to think about it
The model is scripted, so each test knows the tool calls before they run. The refs of the
checkout page are fixed for each load, so the `refs` fixture reads them once from a real snapshot.
The truth is the page, not the model: `page_now(c)` takes a snapshot from the server's own browser.

## Block by block

### Block 1: a frame is a small JPEG

```python
jpeg = base64.b64decode(shot["data"])
assert jpeg[:3] == b"\xff\xd8\xff"  # the JPEG magic number
assert len(jpeg) < 100_000, len(jpeg)
```

- **What:** the `screenshot` event has the URL and a real JPEG, under 100 kB.
- **Why a limit in the test:** each frame goes through the stream as base64. A change to PNG or to
  a full page screenshot would make the stream large. This test catches it.

### Block 2: the pause and the resume

```python
opened = ["tool_call", "tool_result", "screenshot"]
assert kinds(first) == [*opened, "tool_call", "approval", "done"]
asked = c.get(f"/threads/{t1}/pending").json()["requests"][0]
assert asked["name"] == "browser_click" and "'Buy now'" in asked["description"]
```

- **What:** the click on "Buy now" pauses. The pending request names the button. After Approve,
  the result has "Order placed" and the card number is masked.

### Block 3: the second door

```python
with pytest.raises(PermissionError, match="said no"):
    live.browser.click(refs["buy"])
```

- **What:** a risky click that did not go through `ask_on_click` is refused by the Browser.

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

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `Executable doesn't exist at ...chromium...` | No Chromium for Playwright | `uv run playwright install chromium` |
| The `refs` fixture fails | The practice page changed | Look at `data/practice_site/checkout.html` |

## Try it
1. Make `ask_on_click` always return None. Check: the approve test fails, because no `approval`
   event comes, and the Browser refuses the click.
