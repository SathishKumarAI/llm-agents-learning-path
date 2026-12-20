"""Limits: a token bucket for each user (429 with Retry-After), and a cap on the body size (413).

Owns: TokenBucket, take() and BodyLimit (an ASGI middleware).
Does not own: the numbers (agentkit.config) or which routes count (app.py, auth.py).
"""

import math
import time
from collections.abc import Callable
from typing import Any

from fastapi import HTTPException
from starlette.responses import JSONResponse

from agentkit import config


class TokenBucket:
    """Each key has `burst` tokens. A request takes one; tokens come back at `per_min` a minute.
    shortcut: in memory, for each process. Two workers give two buckets: use Redis for more."""

    def __init__(
        self,
        burst: int,
        per_min: float,
        clock: Callable[[], float] = time.monotonic,
        max_keys: int = config.RATE_MAX_KEYS,
    ) -> None:
        self.burst, self.per_s, self.clock, self.max_keys = burst, per_min / 60, clock, max_keys
        self._buckets: dict[str, tuple[float, float]] = {}  # key -> (tokens, at)

    def _level(self, key: str, now: float) -> float:
        tokens, at = self._buckets.get(key, (self.burst, now))
        return min(self.burst, tokens + (now - at) * self.per_s)

    def wait(self, key: str) -> float:
        """0 and one token taken, or the seconds until the next token. A refusal takes nothing."""
        now = self.clock()
        if len(self._buckets) > self.max_keys:  # a full bucket is the same as no bucket
            full = [k for k in self._buckets if self._level(k, now) >= self.burst]
            for k in full:
                del self._buckets[k]
        tokens = self._level(key, now)
        if tokens >= 1:
            self._buckets[key] = (tokens - 1, now)
            return 0.0
        self._buckets[key] = (tokens, now)
        return (1 - tokens) / self.per_s


def take(bucket: TokenBucket, key: str) -> None:
    """One request for `key`, or a 429 with the wait in whole seconds, rounded up."""
    wait = bucket.wait(key)
    if wait > 0:
        seconds = math.ceil(wait)
        raise HTTPException(
            429, f"Slow down. Try again in {seconds} s.", headers={"Retry-After": str(seconds)}
        )


class BodyLimit:
    """Refuse a body larger than its limit before any byte of it is read. uvicorn makes sure a
    body is not longer than its Content-Length, so the header is enough. A chunked body has no
    length: it gets a 411."""

    def __init__(self, app: Any, limit_for: Callable[[str], int]) -> None:
        self.app, self.limit_for = app, limit_for

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http":
            headers = dict(scope["headers"])  # ASGI gives lower-case byte names
            length = headers.get(b"content-length")
            limit = self.limit_for(scope["path"])
            refusal = None
            if length is None and b"chunked" in headers.get(b"transfer-encoding", b""):
                refusal = 411, "Send the body with a Content-Length header."
            elif length is not None and (not length.isdigit() or int(length) > limit):
                refusal = 413, f"The body limit is {limit:,} bytes."
            if refusal:
                response = JSONResponse({"detail": refusal[1]}, status_code=refusal[0])
                return await response(scope, receive, send)
        await self.app(scope, receive, send)
