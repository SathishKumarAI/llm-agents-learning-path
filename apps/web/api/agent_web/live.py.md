# `apps/web/api/agent_web/live.py`

## What this file does
`LiveBrowser` holds one user's browser for the web agent. It sets the allowed sites, asks the approval
question for a risky click, and makes the live view frames. The browser itself and its rules
(the request guard, the password refusal, the risky words) stay in `agentkit.tools.browser`.

## Why it exists
Lesson 36 shows the agent's browser in the chat. The person sees each page that the agent opens,
and says yes before a risky click. The Browser of lessons 22 to 26 asks with a callback. Over HTTP,
the question must be the API's approval flow instead: the run pauses, and a new request resumes it.

## How to think about it
Two doors, both must open for a risky click:

1. **The pause.** `ask_on_click` is the policy's `ask_if` check for `browser_click`. For a risky
   button it returns a question. The run pauses, and the page shows the approval card.
2. **The Browser's own check.** After the yes, the tool runs `Browser.click`. That checks the
   button again and calls `confirm_action`, here `_was_asked`. It says yes only if step 1 asked
   about this button.

The simple version is `confirm_action=lambda name: True`. It works while step 1 never misses.
The real version refuses a risky click that skipped the question, for example because the page
changed. That is the rule of lesson 26: no one asked, so the answer is no.

One user, one browser (issue #49). `checks.py` makes a `LiveBrowser` for each user at their
first turn. Before, the server had one page: user B saw user A's page in the live view, and B's
agent could click on it. Chromium uses 100 MB or more, so `idle()` is true when no turn of the
user started for `WEB_BROWSER_IDLE_S`. Then `Browser.stop()` stops Chromium. The Browser stays,
and the next browser call opens a new page.

The live view: the Browser counts its actions (open, click, type). After each tool result,
`frame()` takes a screenshot only if the count went up. A snapshot reads only, so it gives no
frame.

## Block by block

### Block 1: the allowed sites

```python
self.browser = Browser(
    allow=self.sites,  # these may be local, like the practice site on 127.0.0.1
    approve_site=lambda host: host in hosts,  # and no other site at all
    confirm_action=self._was_asked,
    viewport=config.BROWSER_VIEWPORT,
)
```

- **What:** `allow` lets these `host:port` pairs be local addresses. `approve_site` refuses each
  navigation to another host.
- **Why both:** `allow` alone only opens the private-address guard. Every public site would still
  be open. `approve_site` (lesson 24) makes the list a real allow list.
- **Why `viewport`:** 800 x 500 keeps each frame small. Measured on the practice site: 9,373 to
  13,691 bytes for each JPEG at quality 50.

### Block 2: the question

```python
name = self.browser.risky(str(args.get("ref", "")))
if name is None:
    return None
self._asked.add(name)
return f"Click {name!r} in the browser? It can buy, pay, send or delete."
```

- **What:** the button's risky name, from `Browser.risky`. The question is the text on the
  approval card.
- **Why a text, not a ref:** the first live run showed only `"ref": "f2e5"` on the card. A person
  cannot say yes to that.
- **Why it must be stable:** LangChain runs the check again on the resume. If it then said "no
  question", the tool would run even after a reject.

### Block 3: the frame

```python
if self.browser.actions == self._shown:
    return None
self._shown = self.browser.actions
try:
    url, jpeg = await asyncio.to_thread(self.browser.screenshot)
except Exception:
    return None
```

- **What:** a screenshot after a new action, as base64 in a `screenshot` event.
- **Why `asyncio.to_thread`:** `Browser.screenshot` waits for Playwright's worker thread. That
  wait must not block the server's event loop.
- **Why the `except`:** a frame is extra. If it fails, the turn must go on. A crash here would
  stop the stream in the middle of the agent's run.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `127.0.0.1 is not approved for this browser` | The port is not in `WEB_BROWSER_SITES` | Add `127.0.0.1:<port>` |
| `the person said no to clicking 'Buy now'` with no card | The click skipped the pause (the page changed) | Expected. The agent takes a new snapshot |
| Two chats of one user see each other's page | One browser for each user (a shortcut) | One `Browser` for each thread |
| The page is empty after a long break | No turn for `WEB_BROWSER_IDLE_S`: `idle()` was true and Chromium stopped | Expected. The agent opens the page again |

## Try it
1. Change `_was_asked` to return True. Run `uv run pytest apps/web/api/tests/test_live.py`.
   Check: `test_a_risky_click_that_skipped_the_question_is_refused` fails.
2. Set `SCREENSHOT_QUALITY = 90` in `config.py`. Check the size of a frame with
   `len(base64.b64decode(event["data"]))`. Check: the frame is larger than at quality 50.
