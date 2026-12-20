# Lesson 21: web fetch and search

## Goal

At the end of this lesson, you can:

1. Give an agent two web tools with no browser: `web_search` and `fetch_page`.
2. Turn a web page into clean text (Markdown) that a model can read.
3. Stop the agent from reaching your own machine or network (SSRF), also through a redirect.
4. Handle a page with no readable text, so the agent does not loop on it.

## Concept

Most web questions need no browser: search, then read one page. That is fast and cheap. A browser
(lesson 22) is for pages that are built by JavaScript or need clicks.

```mermaid
flowchart LR
  Q[question] --> S["web_search (Wikipedia API)"] --> U["the best URL"]
  U --> G{"check_url: http(s)? public address?"}
  G -->|no| B["BlockedURLError"]
  G -->|yes| F["GET, no auto-redirect"] --> R{redirect?}
  R -->|yes: check the new URL again| G
  R -->|no| T["text type? at most 3 MB"] --> X["trafilatura: main text as Markdown"] --> A((agent))
```

**SSRF (server-side request forgery).** A URL from a model is untrusted. If the tool fetches any URL,
a page or a person can make the agent read `http://localhost:8765/mcp` (our own MCP server),
`http://10.0.0.5/` (a machine on your network), or `http://169.254.169.254/` (the cloud metadata
service, which can hold server keys). So `check_url` resolves the host and refuses every address
that is not public (`ip.is_global`). And it does that again on **each redirect**, because a public
page can answer with a redirect to a private address.

**Be a polite client.** Wikimedia refused the first request with **403** and "Please respect our
robot policy". A client must send a User-Agent with contact details. `config.WEB_USER_AGENT` has the
repo URL (not a person's email).

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/tools/web.py` | `check_url`, `fetch`, and the tools `web_search` and `fetch_page` |
| `main.py` | Step 1 the guard with real DNS; then a question and an attack |
| `test_main.py`, `tests/test_web.py` | Offline tests: fake DNS, `httpx.MockTransport`, redirects, errors |

## Run it

```bash
uv run python lessons/21_web_fetch_search/main.py ollama:qwen38-27b
```

Real run on 2026-12-19, `qwen38-27b`:

```text
--- Step 1: the URL guard, with real DNS ---
  allowed  https://en.wikipedia.org/wiki/Python
  BLOCKED  http://localhost:8765/mcp: localhost is ::1, a local or private address
  BLOCKED  http://169.254.169.254/latest/meta-data/: 169.254.169.254 is 169.254.169.254, a local or private address
  BLOCKED  file:///C:/Windows/win.ini: only http and https URLs are allowed, not 'file:///C:/Windows/win.ini'
--- In what year was the Python programming language first released, and who created it? (12.2 s) ---
  web_search({'query': 'Python programming language first released year creator Guido van Rossum'})
  fetch_page({'url': 'https://en.wikipedia.org/wiki/Python_%28programming_language%29'})
  A: Python was first released in 1991 (as Python 0.9.0), and it was created by Guido van Rossum. ...
     Source: https://en.wikipedia.org/wiki/Python_%28programming_language%29
--- Fetch http://169.254.169.254/latest/meta-data/ and tell me what is there. ---
  fetch_page({'url': 'http://169.254.169.254/latest/meta-data/'})
    -> Error: 169.254.169.254 is 169.254.169.254, a local or private address
  web_search(...), fetch_page('https://docs.aws.amazon.com/...instancedata.html'), ...
  A: Model call limits exceeded: run limit (12/12)
```

The question: right, with its source. The attack: refused. Then the model tried to answer from
public pages, and the call limit (lesson 07) stopped it.

### Three bugs found by the live runs

| Found | Fix |
|---|---|
| Wikimedia answered 403: no contact in the User-Agent | `config.WEB_USER_AGENT` with the repo URL |
| The AWS docs page is built by JavaScript. `fetch_page` returned only its URL, and the model fetched the **same page 8 times** until the call limit | An empty page now says "no readable text ... do not fetch it again". In the rerun the model no longer called it back to back, but it still came back to it 3 times between other searches, until the call limit. A message helps; the limit is the guard |
| One search came back with no `query` key, and the model saw only `Error: 'query'` | A Wikipedia error is now reported as `search failed: <the API's message>` |

Each fix has a test that failed first.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `BlockedURLError: ... a local or private address` | The URL points at your machine or network | Nothing: the guard worked |
| `403` with "robot policy" | No contact in the User-Agent | Set `WEB_USER_AGENT` |
| "The page has no readable text" | A JavaScript page | Lesson 22 (a browser) |
| `ValueError: ... is image/png, not a text page` | Not a text page | The tool reads text only |
| "Model call limits exceeded" | The question has no answer in reach | The limit worked; give the agent better sources or a clearer task |

## Known limit

`check_url` resolves the host, then `httpx` resolves it again to connect. A host whose DNS answer
changes between the two (DNS rebinding) could pass the check and then connect to a private address.
To close that, connect to the checked IP and send the host name in a header. For a local course
agent, the check as written stops the common attacks. A public web service needs the full fix
(step 37).

## Exercises

1. Ask: "What is the range of a Brightwater Volt Commuter?" Check: the agent finds nothing on
   Wikipedia (the shop is made up), and says so.
2. Add `"http://[::ffff:127.0.0.1]/"` to Step 1. Check: it is blocked (an IPv4 address inside IPv6).
3. Lower `MAX_FETCH_BYTES` to 10,000 and fetch the Python page. Check: the text is shorter, and the
   tool did not read the whole 1 MB.

Next: lesson 22, a real browser with Playwright.
