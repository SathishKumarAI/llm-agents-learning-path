# `src/agentkit/tools/web.py`

## What this file does
It gives two web tools with no browser: `web_search` (the Wikipedia search API) and `fetch_page`
(a page as Markdown). `check_url` refuses non-web schemes and every non-public address, and `fetch`
runs it on every redirect.

## Why it exists
"Look it up" is the most common agent task after "read a file". The tool must be useful (clean
text, sources) and safe (no requests to your own machine or network).

## How to think about it
Treat the URL like a file path in lesson 08: untrusted input, checked after it is resolved. For a
path, "resolved" means `..` and links removed. For a URL, it means the host turned into IP
addresses.

## Block by block

### Block 1: the guard

```python
def check_url(url: str, resolve: Resolver = dns) -> None:
    """Refuse a URL that is not http or https, or whose host resolves to a non-public address."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise BlockedURLError(f"only http and https URLs are allowed, not {url!r}")
    for address in resolve(parts.hostname):
        ip = ipaddress.ip_address(address)
        if not ip.is_global:  # loopback, private, link-local (cloud metadata), reserved, ...
            raise BlockedURLError(f"{parts.hostname} is {ip}, a local or private address")
```

- **Why `is_global`:** one test that covers loopback (`127.0.0.1`, `::1`), private (`10.x`,
  `192.168.x`), link-local (`169.254.x`, where clouds keep metadata), and reserved ranges. A list of
  ranges written by hand would miss one.
- **Why every address:** a host can resolve to a public and a private address. All must be public.
- **Why `resolve` is an argument:** the tests use a fake DNS, so they need no network.
- **`allow` (added in lesson 22):** a set of `"host:port"` that may be local on purpose, like the
  local practice site. It is exact: `127.0.0.1:8000` does not allow `127.0.0.1:8765`. `fetch` takes
  the same `allow`.

### Block 2: redirects by hand

```python
for _ in range(MAX_REDIRECTS + 1):
    check_url(url, resolve)
    with client.stream("GET", url, follow_redirects=False) as response:
        if response.is_redirect:
            url = urljoin(url, response.headers["location"])
            continue
```

- **Why `follow_redirects=False`:** with automatic redirects, `httpx` would follow a redirect to
  `169.254.169.254` with no check. A test sends exactly that redirect.
- **Why `urljoin`:** a `location` can be relative (`/new-page`).

### Block 3: read only text, and only so much

```python
kind = response.headers.get("content-type", "").split(";")[0].strip()
if kind not in TEXT_TYPES:
    raise ValueError(f"{url} is {kind or 'of no known type'}, not a text page")
body = b""
for chunk in response.iter_bytes():
    body += chunk
    if len(body) > config.MAX_FETCH_BYTES:  # stop reading; the rest is not needed
        break
```

- **Why stream:** a 2 GB file must not be read into memory. The loop stops after 3 MB.
- **Then `trafilatura`:** it takes the main text of an HTML page and drops menus and ads. The
  Python page went from 1,011,757 characters of HTML to 79,635 of Markdown (measured).

### Block 4: the empty page

```python
if not text.strip():  # a JavaScript page: with no browser there is nothing to read
    return (
        f"URL: {final}\n\nThe page has no readable text. It may need a browser. "
        "Use another source, and do not fetch it again."
    )
```

- **Why:** the first version returned only the URL. In the live run the model fetched the same AWS
  page 8 times. A clear message tells it to stop.

### Block 5: search errors

```python
data = response.json()
if "error" in data:  # for example a rate limit; the API still answers with HTTP 200
    raise ValueError(f"search failed: {data['error'].get('info', data['error'])}")
```

- **Why:** one live search came back with no `query` key. The model saw `Error: 'query'`, which
  says nothing. Now it sees the API's own message.

## Try it

1. Call `check_url("http://0.0.0.0/")`. Check: blocked (`0.0.0.0` is not global).
