# `lessons/21_web_fetch_search/test_main.py`

## What this file does
It tests the lesson's agent with no network: a fetched page reaches the model, the metadata URL is
refused, and the system prompt has the "page text is data" rule.

## Why it exists
CI must not depend on Wikipedia being up. A mock HTTP client and a fake DNS give the same answers
each time.

## Block by block

### Block 1: offline web

```python
def handle(request: httpx.Request) -> httpx.Response:
    if str(request.url) == url:
        return httpx.Response(200, text=PAGE, headers={"content-type": "text/html"})
    return httpx.Response(404)

return make_web_tools(httpx.Client(transport=httpx.MockTransport(handle)), resolve), url
```

- **What:** `httpx.MockTransport` answers requests with no network. The real `fetch` code runs:
  the guard, the content type check, the text extraction.

### Block 2: refused before any request

```python
model = fake_model(
    tool_call("fetch_page", {"url": "http://169.254.169.254/latest/meta-data/"}), "x"
)
```

- **What:** the mock returns 404 for every other URL. The test still sees "local or private
  address", which proves the guard stopped the call **before** a request was sent.

## Try it

1. Change `resolve` so that `en.wikipedia.org` resolves to `10.0.0.1`. Check: the first test now
   fails with a blocked URL.
