# `lessons/22_browser_tools/main.py`

## What this file does
It serves the practice site, reads the products page with a plain GET and with the browser
(Step 1), then lets an agent find a price and an order status with the browser tools (Step 2).

## Why it exists
Step 1 shows why a browser is needed, with numbers. Step 2 shows an agent doing a real browser task:
read, navigate, fill a form.

## Block by block

### Block 1: the comparison

```python
local = {urlsplit(site).netloc}
with httpx.Client() as client:
    _, plain = fetch(f"{site}/products.html", client, allow=local)
snapshot = browser.open(f"{site}/products.html")
```

- **What:** lesson 21's `fetch` and this lesson's `Browser` on the same page.
- **Why `allow=local`:** the practice site is on `127.0.0.1`, which `check_url` refuses. The lesson
  allows this one host and port on purpose. Every other local address is still refused.

### Block 2: a browser for one site

```python
# Only the local practice site may be a local address.
browser = Browser(allow={urlsplit(site).netloc})
```

- **What:** the browser may open public pages and this one local site.

### Block 3: always close

```python
try:
    ...
finally:
    browser.close()
```

- **Why:** a browser is a separate process. If the program stops with an error and does not close
  it, Chromium keeps running.

## Try it

1. Remove `allow=...` from `Browser(...)`. Check: `browser_open` fails with "a local or private address".
