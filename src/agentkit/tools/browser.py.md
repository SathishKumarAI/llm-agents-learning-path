# `src/agentkit/tools/browser.py`

## What this file does
`Browser` drives one headless Chromium page through Playwright. It reads the page as an
accessibility snapshot with refs, clicks and types by ref, and guards every request. Four tools wrap
it: `browser_open`, `browser_snapshot`, `browser_click`, `browser_type`.

## Why it exists
Pages built by JavaScript, forms, and clicks need a real browser. This is the browser layer of the
course (lesson 22), used again by the browser subagent (lesson 25).

## How to think about it
Three rules make a browser safe and usable for an agent:

1. **Text, not pixels:** the snapshot is what the model reads.
2. **Refs, not positions:** a click names an element from the latest snapshot.
3. **Every request is checked:** not only the URL the agent asked for.

## Block by block

### Block 1: one worker thread

```python
self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="browser")
...
def _run[T](self, fn: Callable[[], T]) -> T:
    return self._worker.submit(fn).result()
```

- **What:** every browser action runs on the same one thread.
- **Why:** Playwright's sync API must be used from the thread that started it. LangGraph can run
  tools on other threads, and an async agent runs sync tools in a thread pool. One worker thread
  makes all of that safe.
- **Why `[T]` (lesson 36):** `screenshot()` returns bytes and `risky()` returns a name or None.
  One generic helper keeps every action on the worker.

### Block 2: the request guard

```python
def _guard(self, route: Route) -> None:
    """Every request of the page: navigation, redirect, image, script, the page's own fetch."""
    url = route.request.url
    if urlsplit(url).scheme in ("data", "blob", "about"):
        route.continue_()
        return
    try:
        check_url(url, self.resolve, self.allow)
    except BlockedURLError:
        self.blocked.append(url)
        route.abort("blockedbyclient")
        return
    route.continue_()
```

- **What:** `context.route("**/*", self._guard)` sends every request of the page here first.
- **Why:** a page can load `<img src="http://169.254.169.254/...">` or call `fetch()` to your LAN.
  A test serves such a page; the request is aborted and named in the snapshot.
- **Why `data`, `blob`, `about` pass:** they never leave the browser.

### Block 3: the snapshot

```python
text = page.aria_snapshot(mode="ai")  # Playwright's AI mode: each element has [ref=eN]
```

- **What:** a YAML-like tree of roles and names: `textbox "Order number" [ref=e4]`.
- **Measured:** 1,132 characters for the products page, against 15,264 bytes for a screenshot.

### Block 4: refs

```python
# e12 is an element; f2e12 is element 12 inside frame 2 (an iframe), as Playwright writes it.
_REF = re.compile(r"(f\d+)?e\d+")
...
locator = self._page_now().locator(f"aria-ref={ref}")
if locator.count() == 0:
    raise ValueError(f"no element {ref} on this page now; take a new snapshot")
```

- **What:** a ref must have the right form, and must exist on the page now.
- **Why the `f` prefix:** after a navigation, Playwright prefixes refs (`f1e3`). The first version
  accepted only `e\d+` and refused real refs that the model sent.

### Block 5: settle

```python
# shortcut: a fixed wait for the page's scripts; a site with slow updates needs a wait-for.
page = self._page_now()
self.actions += 1
page.wait_for_timeout(config.BROWSER_SETTLE_MS)
```

- **What (lesson 36):** each open, click and type ends here, so `actions` counts them. The web
  app's live view takes a frame only when the count goes up.

- **Why a fixed wait:** the products table appears 300 ms after load. 500 ms covers it. A real site
  with slow updates needs a wait for a specific element.

### Block 6: a running Chrome, and a site gate (lesson 24)

```python
if self.cdp_endpoint:
    # The person's own browser: open one new page in its existing context, and guard
    # only that page. Their other tabs are never touched.
    browser = self._pw.chromium.connect_over_cdp(self.cdp_endpoint)
    context = browser.contexts[0] if browser.contexts else browser.new_context()
    self._page = context.new_page()
    self._page.route("**/*", self._guard)
```

- **Why `page.route` here and `context.route` for a launched browser:** in the person's browser the
  guard must cover only our page. In our own browser, the whole context is ours.
- **`stop()` and `close()`:** `stop()` ends Chromium and keeps the worker, so the next call starts
  a new page (the web app stops idle browsers, lesson 37). `close()` is `stop()` and then the end
  of the worker. `running` is true while Chromium is started.
- **`close()`:** with CDP, it closes only our page and disconnects. A test checks that the Chrome
  process is still alive after it.

```python
if route.request.is_navigation_request() and not self._site_ok(url):
    self.blocked.append(f"{url} (not approved: {urlsplit(url).hostname})")
    route.abort("blockedbyclient")
    return
```

- **What:** each navigation to a new host calls `approve_site(host)` once. Yes and no are both kept
  (`approved`, `refused`). The first version forgot a "no" and asked the person again.
- **Back from the error page:** an aborted navigation shows `chrome-error://chromewebdata/`.
  `_settle` goes back to the last page, so the agent is not left on an error page.

```python
if field.evaluate("e => e.type") == "password":
    raise PermissionError(
        "the agent never types into a password field; ask the person to sign in"
    )
```

- **Why:** an agent that types passwords must hold them. The person signs in; the agent goes on.

### Block 7: risky clicks and a trace (lesson 26)

```python
if not _RISKY.search(name):
    return None
return next(line for line in name.splitlines() if _RISKY.search(line)).strip()[:60]
```

```python
name = self._risky_name(element)
if name is not None:
    if self.confirm_action is None:
        raise PermissionError(f"clicking {name!r} needs the person's approval")
    if not self.confirm_action(name):
        raise PermissionError(f"the person said no to clicking {name!r}")
```

- **What:** `name` is the element's `aria-label`, text or value. A whole-word match with
  `config.RISKY_WORDS` stops the click until the person says yes. No `confirm_action` means no.
- **Why all the text inside:** live, llama3.1:8b clicked the page's container. Playwright clicks at
  the center, which can be the "Buy now" button. So the container counts as risky.
- **Why the short name:** the first version showed the container's whole text in the question,
  with the card number in it.
- **Why `_risky_name` is its own method (lesson 36):** `risky(ref)` uses the same rule before the
  click. The web API asks its approval question with it, then the click checks again.

### Block 8: the live view (lesson 36)

```python
def go() -> tuple[str, bytes]:
    page = self._page_now()
    return page.url, page.screenshot(type="jpeg", quality=quality)
```

- **What:** the URL and a JPEG of the viewport, on the worker thread.
- **Why the viewport, not the full page:** a long page gives a tall image. The person needs to see
  what the agent sees now. With `viewport=(800, 500)` each frame was 9 kB to 14 kB.
- **Why `viewport` is a parameter:** the lessons before keep Playwright's 1280 x 720. The web app
  sets `config.BROWSER_VIEWPORT`.

```python
if self.trace_path:
    # Only in our own browser: in the person's browser it would record their tabs.
    context.tracing.start(screenshots=True, snapshots=True)
```

- **What:** `close()` writes the trace. `uv run playwright show-trace <path>` shows each action with
  a screenshot and the DOM before and after.

## Try it

1. Make a page that calls `fetch("http://127.0.0.1:8765/mcp")` in a script, serve it, and open it.
   Check: the snapshot ends with "Blocked requests: http://127.0.0.1:8765/mcp".
