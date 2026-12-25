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
     "--headless=new", "about:blank", *NO_SANDBOX],
    ...
)
...
finally:
    chrome.kill()
    chrome.wait(timeout=CHROME_EXIT_S)  # killed, but under load slow to exit: see above
```

- **What:** Playwright's own Chromium, a free port, a new temporary profile.
- **Why `NO_SANDBOX` on Linux:** Ubuntu 23.10 and later block Chrome's sandbox for a normal user.
  Playwright's own launch passes `--no-sandbox` there. Without it, the first CI run got
  `ECONNREFUSED`, and the wait loop now raises a clear error if the port never opens.
- **Why we stop it ourselves:** we started this process, so we stop it, by its handle. The lesson
  never stops a process that it did not start.
- **Why `CHROME_EXIT_S` is 120 s (issue #51):** a kill is final, but the exit is not instant. With
  16 busy loops on 16 cores, the exit took 0.35 s to 56.7 s (median 5.5 s, 20 runs). The old 10 s
  limit raised `TimeoutExpired` in the `finally`, after the test's own checks had passed: 3 of
  20 runs failed. The port wait never failed. A retry does not help a process that is already
  killed; only a longer wait does.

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
