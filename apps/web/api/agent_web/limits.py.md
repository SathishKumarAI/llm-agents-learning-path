# `apps/web/api/agent_web/limits.py`

## What this file does
`TokenBucket` limits how often one key (a user ID, a login name) can do a thing. `take()` turns a
"no" into a 429 with `Retry-After`. `BodyLimit` is an ASGI middleware. It refuses a body that is too
large (413) or has no length (411), before any byte of it is read.

## Why it exists
One model turn costs seconds of GPU (Ollama) or money (a hosted model). One user in a loop can
take all of it. A huge body can fill the server's memory. Both are cheap to stop at the door.

## How to think about it
A bucket holds `burst` tokens. Each request takes one. Tokens come back at a fixed speed. So a
person can send five quick messages, and then one each 6 s. The simplest version is "N in each
minute" (a fixed window), but that lets 2N through at the edge of two windows.

| Key | Bucket | Counts |
|---|---|---|
| user ID | `turn_limit`: 5, then 10 a minute | `POST .../messages`, `.../resume`, `.../files` |
| login name | `login_limit`: 5, then 5 a minute | `POST /auth/login`, `/auth/register` |

This bucket is in memory, for each process. Two uvicorn workers have two buckets, so the real
limit is two times larger. Use Redis (or the proxy's own limit) for more than one process.

## Block by block

### Block 1: the level of a bucket now

```python
def _level(self, key: str, now: float) -> float:
    tokens, at = self._buckets.get(key, (self.burst, now))
    return min(self.burst, tokens + (now - at) * self.per_s)
```

- **What:** no timer runs. The level is computed from the last time and the speed.
- **Why `time.monotonic` (the default clock):** the wall clock can jump back. A monotonic clock
  cannot. Tests pass their own clock, so they do not sleep.

### Block 2: take one, or say how long to wait

```python
tokens = self._level(key, now)
if tokens >= 1:
    self._buckets[key] = (tokens - 1, now)
    return 0.0
self._buckets[key] = (tokens, now)
return (1 - tokens) / self.per_s
```

- **What:** 0 means yes. A number is the seconds until the next token.
- **Why a refusal takes nothing:** a user who waits gets in when the wait ends. A refusal that
  took a token would punish each retry.

### Block 3: the memory of the bucket stays small

```python
if len(self._buckets) > self.max_keys:  # a full bucket is the same as no bucket
    full = [k for k in self._buckets if self._level(k, now) >= self.burst]
    for k in full:
        del self._buckets[k]
```

- **What:** past 10,000 keys, the full buckets go.
- **Why:** login names come from the caller. Random names would grow the dict for ever. A full
  bucket holds no state that matters.

### Block 4: the 429

```python
seconds = math.ceil(wait)
raise HTTPException(
    429, f"Slow down. Try again in {seconds} s.", headers={"Retry-After": str(seconds)}
)
```

- **What:** `Retry-After` in whole seconds, rounded up, as RFC 9110 asks.
- **Why round up:** a client that waits 5 s for a wait of 5.2 s gets a second 429.

### Block 5: the body size, before the body

```python
if length is None and b"chunked" in headers.get(b"transfer-encoding", b""):
    refusal = 411, "Send the body with a Content-Length header."
elif length is not None and (not length.isdigit() or int(length) > limit):
    refusal = 413, f"The body limit is {limit:,} bytes."
```

- **What:** the check reads only the headers.
- **Why the header is enough:** uvicorn (h11 or httptools) does not give the app more bytes than
  `Content-Length` says. A chunked body has no length, so it gets a 411.
- **Why an ASGI class, not `@app.middleware("http")`:** the decorator form wraps the body in a
  stream object. A plain ASGI class is the smallest code that can answer before `receive` runs.
- **Limit for each path:** `/files` has the upload limit; every other path has
  `WEB_MAX_BODY_BYTES`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `429 Slow down. Try again in 3 s.` in the chat | Six turns in a few seconds | Wait. Or raise `TURN_BURST` in `config.py` |
| The limit seems two times larger | Two uvicorn workers, two buckets | Run one worker, or keep the buckets in Redis |
| `413 The body limit is 64,000 bytes.` | A JSON body over the limit | Send a shorter message. The UI sends one message only |
| `411` from a script | The script sends a chunked body | Send the body with a length (`json=` in httpx does) |

## Try it
1. In a test, make `TokenBucket(burst=1, per_min=60, clock=...)` and call `wait()` twice. Check:
   the second call returns 1.0.
2. Set `TURN_BURST = 1`, start the API, and send two messages. Check: the second gets 429 and a
   `Retry-After: 6` header.
