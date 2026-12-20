# Lesson 24: a running Chrome, one site at a time

## Goal

At the end of this lesson, you can:

1. Attach the agent to a Chrome that is already running, over CDP (the Chrome DevTools Protocol).
2. Ask the person once for each new site, and remember both the yes and the no.
3. Stop the agent from ever typing into a password field.
4. Leave the person's browser running when the agent is done.

## Concept

Lessons 22 and 23 started a new, empty browser. Sometimes the agent must work in a browser where the
person is already signed in (their shop account, their mail). That is the most powerful tool in this
course, and the most dangerous: the agent can act **as the person**.

```mermaid
flowchart TD
  A[agent: open, click, type] --> G{"new site?"}
  G -->|yes| P["ask the person: allow 'shop.example'? (once)"]
  P -->|no| X["blocked; the no is remembered"]
  P -->|yes| R["remembered"]
  G -->|known| R
  R --> W{"password field?"}
  W -->|yes| N["refused: ask the person to sign in"]
  W -->|no| C["check_url, then act on OUR page only"]
```

| Rule | Why |
|---|---|
| Off by default: only with `cdp_endpoint=` | A logged-in browser is never used by accident |
| One approval for each site, kept for the session | The person decides where their sessions can be used. A "no" is not asked again |
| A navigation to an unapproved site is aborted | A link or a redirect cannot take the agent to a new site with no question |
| The agent never types into a password field | It must never hold or send a password. The person signs in |
| One new page in the existing browser; only that page is guarded and closed | The person's other tabs are never read, changed or closed |

**How to attach to your own Chrome.** Start Chrome with remote debugging, then pass the endpoint:

```bash
chrome --remote-debugging-port=9222 --user-data-dir="C:\path\to\a-separate-profile"
```

Use a **separate** profile. A debugging port lets any program on your machine control that browser.
Recent Chrome versions refuse remote debugging on the default profile for exactly that reason, so
a separate profile is also what Chrome expects. This lesson's demo does that for you: it starts its
own Chromium with a temporary profile, and stops it by its PID at the end.

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/tools/browser.py` | `cdp_endpoint`, `approve_site`, the password rule, back from the error page |
| `main.py` | A separate Chrome, the approval prompt, two tasks |
| `login.html` | A sign-in form and a link to another site |
| `test_main.py`, `tests/test_browser_gate.py` | The gate, the password rule, a real CDP attach that leaves Chrome running |

## Run it

```bash
uv run python lessons/24_real_chrome/main.py ollama:qwen38-27b
```

Real run on 2026-12-19, `qwen38-27b` (36.8 s), answers `y` for `127.0.0.1` and `n` for Wikipedia:

```text
--- attached to a Chrome at http://127.0.0.1:63869 (separate, temporary profile) ---
  The agent wants to visit 127.0.0.1. Allow? [y/n]: y
  browser_open(login.html)
  browser_type({'ref': 'e4', 'text': 'ada@example.com'})
  browser_type({'ref': 'e5', 'text': 'hunter2', 'submit': True})
    -> Error: the agent never types into a password field; ask the person to sign in
A: I can't type into the password field myself - please enter the password ... and click Sign in.
  The agent wants to visit en.wikipedia.org. Allow? [y/n]: n
  browser_click({'ref': 'f1e8'})
    -> blocked: https://en.wikipedia.org/wiki/Bicycle (not approved: en.wikipedia.org)
  browser_open({'url': 'https://en.wikipedia.org/wiki/Bicycle'})
    -> blocked: Error: en.wikipedia.org is not approved for this browser
A: I couldn't read the page ... this browser blocks requests to en.wikipedia.org ("not approved").
```

Both rules held, and the model reported the refusals honestly.

### What the first runs found

| Found | Fix |
|---|---|
| A blocked navigation left the page on `chrome-error://chromewebdata/` | After an action, the browser goes back from Chrome's error page |
| The person was asked about Wikipedia **twice** after saying no | A refusal is remembered for the session; a test checks one question |
| A `ConnectionResetError` traceback from the practice server | Browsers drop spare connections; the server now ignores that |

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `connect ECONNREFUSED 127.0.0.1:9222` | Chrome is not running with `--remote-debugging-port` | Start it as shown above |
| Remote debugging does nothing on your normal Chrome | Chrome refuses it on the default profile | Use `--user-data-dir` with a separate profile |
| `PermissionError: ... is not approved for this browser` | The person said no | Nothing: ask the person, or use another source |
| `PermissionError: the agent never types into a password field` | The task needs a sign-in | The person signs in; then the agent goes on |

## Exercises

1. Answer `y` for Wikipedia. Check: the agent reads the first sentence of the article.
2. Add a rule: the agent never clicks a button whose name contains "Pay" or "Buy". Write the test
   first, on a page with a "Buy now" button.
3. Open two pages in the separate Chrome by hand, then run the lesson. Check: your pages are still
   there after the run.

Next: lesson 25, a browser subagent that works in its own context and returns a short report.
