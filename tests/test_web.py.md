# `tests/test_web.py`

## What this file does
It tests the web tools with a fake DNS and `httpx.MockTransport`: 6 blocked URLs, an allowed URL,
the page text, a redirect to a private address, a safe redirect, a non-text page, too many
redirects, search results, an empty page, and a search API error.

## Why it exists
SSRF is easy to get almost right. Each test is one way an attacker can try to reach a private
address: directly, through a redirect, through IPv6, through a scheme that is not http.

## Block by block

### Block 1: a fake DNS with attacker hosts

```python
def resolve(host: str) -> list[str]:
    """A fake DNS: known test hosts, plus the private addresses an attacker would use."""
    private = {"localhost": ["127.0.0.1"], "metadata.example": ["169.254.169.254"],
               "intranet.example": ["10.0.0.5"], "v6.example": ["::1"]}  # fmt: skip
    return {**PUBLIC, **private}[host]
```

- **What:** a public-looking name can point at a private address. The guard must check the address,
  not the name.

### Block 2: the redirect attack

```python
hop = httpx.Response(302, headers={"location": "http://metadata.example/latest/meta-data/"})
with pytest.raises(BlockedURLError, match="169.254.169.254"):
    fetch("https://shop.example/go", client({"https://shop.example/go": hop}), resolve)
```

- **What:** a public page redirects to the metadata service. The second hop is refused.

## Try it

1. In `web.py`, change `follow_redirects=False` to `True`. Check: the redirect test fails (the mock
   then never shows the hop to the guard).
