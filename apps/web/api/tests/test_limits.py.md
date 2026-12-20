# `apps/web/api/tests/test_limits.py`

## What this file does
Tests of `limits.py` and the CORS setting. The token bucket runs with a fake clock. Turns and
login guesses get a 429 with `Retry-After`. A long message gets a 422, a big body a 413, and a
chunked body a 411. CORS is off by default.

## Why it exists
A limit that does not work looks the same as a limit that works, until the day it is needed.

## How to think about it
The bucket gets a fake clock, so a test moves time with `clock.now += 4` and never sleeps. The
HTTP tests use the real numbers from `config.py`, so a change of a number keeps the tests true.

## Block by block

### Block 1: a fake clock

```python
clock = Clock()
bucket = TokenBucket(burst=2, per_min=6, clock=clock)  # one token each 10 s
assert [bucket.wait("ada"), bucket.wait("ada")] == [0.0, 0.0]
assert bucket.wait("ada") == 10.0
```

- **What:** two at once, then a wait of 10 s. After 4 s, the wait is 6 s: a refusal took nothing.

### Block 2: the sixth turn

```python
slow = c.post(f"/threads/{t}/messages", json={"text": "hi"})
assert slow.status_code == 429
assert int(slow.headers["retry-after"]) == 60 // config.TURN_PER_MIN
```

- **What:** `TURN_BURST` turns pass, the next is a 429 with a 6 s wait. Then a read still passes.

### Block 3: CORS

```python
with signed_in(tmp_path) as c:
    r = c.options("/threads", headers=ask)
    assert "access-control-allow-origin" not in r.headers
```

- **What:** with no `cors_origins`, a preflight gets no allow header, so a browser blocks the
  call. With an allow list, only the listed origin gets the header.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| The 429 test passes on its own but fails in the suite | A shared bucket | Each test makes its own app, so its own buckets |

## Try it
1. Set `TURN_BURST = 2` in `config.py`. Run this file. Check: it passes, because the test reads
   the constant.
