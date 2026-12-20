# `lessons/24_real_chrome/main.py`

## What this file does
It starts a separate Chromium with remote debugging and a temporary profile, attaches the agent to
it over CDP, asks the person about each new site, and runs two tasks: a sign-in, and a link to an
outside site.

## Why it exists
It shows the rules of a logged-in browser in action, with real refusals, and without ever touching
the person's own browser.

## Block by block

### Block 1: a separate Chrome

```python
chrome = subprocess.Popen(
    [executable, f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
     "--headless=new", "about:blank"],
    ...
)
...
finally:
    chrome.kill()
    chrome.wait(timeout=10)
```

- **What:** Playwright's own Chromium, a free port, a new temporary profile.
- **Why we stop it ourselves:** we started this process, so we stop it, by its handle. The lesson
  never stops a process that it did not start.

### Block 2: the question

```python
def ask_person(host: str) -> bool:
    answer = input(f"\n  The agent wants to visit {host}. Allow? [y/n]: ").strip().lower()
```

- **Why "visit" and the host only:** the person decides about a site, not about each URL. One
  question for each site keeps the questions few, so each one gets read.

### Block 3: two tasks, one browser

```python
messages = agent.invoke({"messages": [("user", TASK.format(site=site))]})["messages"]
more = agent.invoke({"messages": [("user", LINK_TASK.format(site=site))]})[
    "messages"
]
```

- **Why a second task:** in the first, the agent stopped at the password, so it never tried the link.
  The second task tests the site gate with a click and a direct open.

## Try it

1. Answer `y` to both questions. Check: the second task reads Wikipedia.
