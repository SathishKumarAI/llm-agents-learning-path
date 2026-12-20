# `lessons/24_real_chrome/test_main.py`

## What this file does
It checks that the separate Chrome starts with a debugging endpoint and is gone after the block,
that the question reads yes and no, and that the sign-in page has a password field and an outside
link.

## Why it exists
`separate_chrome` starts a process. A test must prove that it also stops it: a Chrome left running
with an open debugging port is a door into the machine.

## Block by block

```python
with lesson.separate_chrome() as endpoint:
    assert httpx.get(f"{endpoint}/json/version", timeout=5).status_code == 200
# After the block, the Chrome that we started is gone.
```

- **What:** the endpoint answers inside the block and refuses after it.

## Try it

1. Remove `chrome.kill()` from `separate_chrome`. Check: the first test fails.
