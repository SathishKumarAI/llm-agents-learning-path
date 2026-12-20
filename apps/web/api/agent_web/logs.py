"""JSON logs: one line for each request and one for each agent turn, with the request ID in both.

Owns: JsonFormatter, configure_logging(), the request ID (REQUEST_ID, clean_request_id) and
RequestLog, the ASGI middleware that writes the request line and sets X-Request-ID.
Does not own: the turn line's fields (sse.py) or the metrics (metrics.py).
"""

import json
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar
from typing import Any

from agentkit import config

log = logging.getLogger("agent_web")
# The ID of the request that runs now. The turn line in sse.py gets it with no extra argument.
REQUEST_ID: ContextVar[str] = ContextVar("request_id", default="-")
_SAFE_ID = re.compile(r"[A-Za-z0-9._-]+")


class JsonFormatter(logging.Formatter):
    """One JSON object for each line: time, level, logger, message, request ID, and the fields
    from `extra={"fields": {...}}`. A field is only what the caller puts there: never a body."""

    converter = time.gmtime  # the "Z" in ts: times in UTC

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S") + f".{int(record.msecs):03d}Z",
            "level": record.levelname.lower(),
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info).splitlines()[-1]
        return json.dumps(line, ensure_ascii=False, default=str)


def _with_request_id(record: logging.LogRecord) -> bool:
    """A logger filter: it runs when the line is made, while the request's context is still
    there. A handler that formats later (a queue, pytest's caplog) still gets the right ID."""
    record.request_id = REQUEST_ID.get()
    return True


log.addFilter(_with_request_id)


def configure_logging(level: str = config.LOG_LEVEL) -> None:
    """JSON lines on stdout for the agent_web logger. Safe to call more than once."""
    if not any(isinstance(h.formatter, JsonFormatter) for h in log.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        log.addHandler(handler)
    log.setLevel(level)


def clean_request_id(sent: str | None) -> str:
    """The client's ID if it is short and safe to log; else a new one. A log line must not carry
    a newline or a fake field that a client wrote."""
    if sent and len(sent) <= config.REQUEST_ID_MAX_CHARS and _SAFE_ID.fullmatch(sent):
        return sent
    return uuid.uuid4().hex


class RequestLog:
    """For each HTTP request: X-Request-ID in and out, then one "request" line at the end. The
    route is the template (/threads/{thread_id}), so a thread ID is not a metric label."""

    def __init__(self, app: Any, on_done: Any = None) -> None:
        self.app, self.on_done = app, on_done

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        sent = headers.get(config.REQUEST_ID_HEADER.encode(), b"").decode("latin-1")
        request_id = clean_request_id(sent)
        token = REQUEST_ID.set(request_id)
        status, start = 500, time.perf_counter()

        async def send_with_id(message: Any) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                id_header = (config.REQUEST_ID_HEADER.encode(), request_id.encode())
                message["headers"] = [*message.get("headers", []), id_header]
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            seconds = time.perf_counter() - start
            route = getattr(scope.get("route"), "path", None) or "unmatched"
            fields = {
                "event": "request",
                "method": scope["method"],
                "route": route,
                "status": status,
                "duration_ms": round(seconds * 1000, 1),
                "user": scope.get("state", {}).get("user", "-"),
            }
            log.info("request", extra={"fields": fields})
            if self.on_done is not None:
                self.on_done(scope["method"], route, status, seconds)
            REQUEST_ID.reset(token)
