# `src/agentkit/practice_site.py`

## What this file does
`serve()` starts a local HTTP server for `data/practice_site/` on `127.0.0.1` with a free port, and
yields its base URL. The server stops when the `with` block ends.

## Why it exists
Browser lessons and evals (lesson 28) need a website with fixed pages and known answers. A site on
the internet can change or go down. A local site is the same every time, and needs no network.

## Block by block

### Block 1: a free port

```python
server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
```

- **Why port 0:** the OS picks a free port. Two tests at once, or another program on port 8000,
  cannot clash.
- **Why `127.0.0.1` and not `0.0.0.0`:** only this machine can reach it.

### Block 2: quiet

```python
def log_message(self, format: str, *args: object) -> None:  # no line for each request
    pass
```

- **Why:** the standard handler prints a line for each request, which hides the lesson's output.

### Block 3: dropped connections are normal

```python
class _QuietServer(ThreadingHTTPServer):
    def handle_error(self, request: object, client_address: object) -> None:
        # A browser often opens a spare connection and drops it. That is normal, not an error.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)  # type: ignore[arg-type]
```

- **Why:** in lesson 24, Chrome dropped a spare connection, and the server printed a
  `ConnectionResetError` traceback in the middle of the lesson's output. Other errors still print.

## Try it

1. Run `uv run python -c "from agentkit.practice_site import serve; import time; s = serve(); print(s.__enter__()); time.sleep(60)"`
   and open the URL in your own browser. Check: you see the shop.
