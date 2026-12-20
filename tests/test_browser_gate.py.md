# `tests/test_browser_gate.py`

## What this file does
It tests the rules for a logged-in browser: one question for each site, a refused site, a link to an
unapproved site, no typing into a password field, a remembered refusal, and a real CDP attach that
leaves the browser running.

## Why it exists
These rules protect the person's accounts. Each one gets a test that a real browser runs.

## Block by block

### Block 1: a link to an unapproved site

```python
page = b.open(f"{site}/login.html")
out = b.click(ref(page, 'link "Bicycles on Wikipedia"'))
...
assert "not approved: en.wikipedia.org" in out
assert "/login.html" in out.splitlines()[0]  # still on the first page
```

- **What:** the click is aborted, the reason is in the snapshot, and the page is the sign-in page,
  not Chrome's error page.
- **No network:** the gate aborts before any request, so this test does not reach Wikipedia.

### Block 2: a real CDP attach

```python
chrome = subprocess.Popen(
    [executable, f"--remote-debugging-port={port}", f"--user-data-dir={tmp_path / 'profile'}",
     "--headless=new", "about:blank", *NO_SANDBOX],
    ...
)
...
assert chrome.poll() is None  # our close did not stop the person's browser
```

- **What:** the agent attaches, works, and closes. The Chromium process is still alive after that.

## Try it

1. In `browser.py`, remove `self._page.close()` from `close()`. Check: the tests still pass. Then
   think about why the page would stay open in the person's browser.
