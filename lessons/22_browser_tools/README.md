# Lesson 22: browser tools

## Goal

At the end of this lesson, you can:

1. Give an agent a real browser (headless Chromium, through Playwright) with four tools.
2. Read a page as an **accessibility snapshot with refs**: text, not pixels.
3. Act on elements by ref, and know why a ref from an old page fails.
4. Guard **every** request that the page makes, not only the URL the agent opens.

## Concept

Lesson 21's `fetch_page` reads the HTML that the server sends. Many pages are built by JavaScript
after they load, so that HTML has nothing in it. A browser runs the JavaScript, then shows the page.

```mermaid
sequenceDiagram
  participant A as agent
  participant B as Browser (one worker thread)
  participant P as Chromium page
  A->>B: browser_open(".../order-status.html")
  B->>P: goto; every request passes the guard (check_url)
  P-->>B: aria_snapshot(mode="ai")
  B-->>A: textbox "Order number" [ref=e4], button "Check status" [ref=e5]
  A->>B: browser_type(ref="e4", text="13", submit=True)
  B->>P: fill, Enter, wait for the page's script
  B-->>A: status: "Order 13: Out for delivery"
```

| Way to see a page | What the model gets | Size, products page |
|---|---|---|
| plain HTTP GET (lesson 21) | the HTML before scripts run: **no products** | |
| accessibility snapshot | roles, names and text, each with a `[ref=eN]` | 1,132 characters |
| screenshot | pixels; needs a vision model, and acts by x/y position | 15,264 bytes of PNG |

**Why a snapshot first.** It is text, so every model can read it. Each element has a ref, so a click
names an element, not a position. A screenshot is for pages where the snapshot is not enough
(canvas, charts). Playwright 1.66 has the snapshot built in: `page.aria_snapshot(mode="ai")`, the
same format that Playwright MCP uses.

**Refs belong to one page.** After a navigation, Playwright gives refs a frame prefix (`f1e3`,
`f1e4`, ...). A ref from the old page then finds nothing, and the tool says "take a new snapshot".

**Guard every request.** A page can load an image, a script or call `fetch()` on any URL, including
`http://169.254.169.254/`. The browser's `route()` hook sends **every** request through lesson 21's
`check_url`, and aborts the ones that fail. Only the local practice site is allowed to be local, by
name (`allow={"127.0.0.1:<port>"}`).

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/tools/browser.py` | `Browser` (Playwright on one worker thread, the request guard) and 4 tools |
| `src/agentkit/practice_site.py` | `serve()`: the practice site on `127.0.0.1` with a free port |
| `data/practice_site/*.html` | Home, a product table built by JavaScript, an order-status form |
| `main.py`, `test_main.py`, `tests/test_browser.py` | The demo, and 10 browser tests in real headless Chromium |

## Run it

```bash
uv run playwright install chromium    # once, about 140 MB
uv run python lessons/22_browser_tools/main.py ollama:qwen38-27b
```

Real runs on 2026-12-19:

```text
--- Step 1: a JavaScript page, with no browser and with one ---
  plain GET text has 'Volt Cargo': False
  browser snapshot (1132 characters) has 'Volt Cargo': True
  a screenshot of the same page: 15264 bytes of PNG
--- Step 2: the agent uses the browser ---          (qwen38-27b, 18.4 s)
  browser_open(index.html), browser_click(e5), ..., browser_open(order-status.html)
  browser_type({'ref': 'e4', 'text': '13', 'submit': True}), ...
  A: Volt Cargo price: 3150. Order 13 status: Out for delivery
```

`llama3.1:8b` used refs that did not match the elements it wanted (it typed into `e2`, a heading) and
gave up in 13.5 s. Browser tasks need a strong model.

### What the first runs found

| Found | Fix |
|---|---|
| The model typed `13` with `submit=True`, and nothing happened. My practice page listened only for a button click, so Enter did nothing | The page is now a real `<form>`: Enter and the button both submit. A real order form works that way, so this fixes the site, not the model |
| The model sent a ref `f3e3`, and my check refused it (`e\d+` only) | `f3e3` is a real Playwright ref (frame 3, element 3) after a navigation. The check now accepts `f<n>e<n>` |
| The model clicked "Products" twice | Not a wait bug (a test showed the click returns the new page). The second click used the old ref, which now gives "take a new snapshot" |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `Executable doesn't exist at ...chromium...` | Chromium is not installed | `uv run playwright install chromium` |
| `no element e5 on this page now; take a new snapshot` | A ref from an older page | Use the refs of the latest snapshot |
| `a ref looks like e12, not '#check'` | A CSS selector instead of a ref | Use the `[ref=...]` from the snapshot |
| A text appears only after a long wait | A fixed settle time of 500 ms | Raise `BROWSER_SETTLE_MS`, or add a wait-for |
| `Blocked requests: http://...` at the end of a snapshot | The page asked for a private address | Nothing: the guard worked |

## Exercises

1. Ask the agent for the price of every e-bike on the products page. Check: Volt Commuter 2380 and
   Volt Cargo 3150.
2. Ask for order 99. Check: the agent reports "No order with number 99", not a made-up status.
3. Run with `headless=False` in `Browser(...)`. Check: you can watch the browser work.

Next: lesson 23, the same browser through MCP servers (Playwright MCP and Chrome DevTools MCP).
