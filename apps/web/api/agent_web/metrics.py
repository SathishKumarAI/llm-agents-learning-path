"""Prometheus metrics: requests, turn time, tokens and cost by model, and the GET /metrics route.

Owns: Metrics (one registry for each app, so tests can make many apps) and metrics_route().
Does not own: when a request or a turn ends (logs.py, sse.py) or the prices (agentkit.costs).
"""

import hmac
from typing import Any

from fastapi import HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram
from prometheus_client.exposition import generate_latest

from agentkit import config


class Metrics:
    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        buckets = config.REQUEST_SECONDS_BUCKETS
        r = self.registry
        self.requests = Counter(
            "agent_requests", "HTTP requests", ["method", "route", "status"], registry=r
        )
        self.request_seconds = Histogram(
            "agent_request_seconds", "HTTP request time", ["route"], buckets=buckets, registry=r
        )
        self.turn_seconds = Histogram(
            "agent_turn_seconds", "One agent turn, start to end", ["model"], buckets=buckets,
            registry=r,
        )  # fmt: skip
        self.tokens = Counter("agent_tokens", "Model tokens", ["model", "direction"], registry=r)
        self.tool_calls = Counter("agent_tool_calls", "Tool calls", ["model"], registry=r)
        self.cost = Counter(
            "agent_cost_usd", "Cost from config.PRICES; models with no price add 0", ["model"],
            registry=r,
        )  # fmt: skip

    def request_done(self, method: str, route: str, status: int, seconds: float) -> None:
        self.requests.labels(method, route, str(status)).inc()
        self.request_seconds.labels(route).observe(seconds)

    def turn_done(self, turn: dict[str, Any]) -> None:
        model = turn["model"]
        self.turn_seconds.labels(model).observe(turn["duration_ms"] / 1000)
        self.tokens.labels(model, "in").inc(turn["tokens_in"])
        self.tokens.labels(model, "out").inc(turn["tokens_out"])
        self.tool_calls.labels(model).inc(turn["tool_calls"])
        self.cost.labels(model).inc(turn["cost_usd"] or 0.0)


async def metrics_route(request: Request) -> Response:
    """Off (404) when METRICS_TOKEN is empty. Else only `Authorization: Bearer <METRICS_TOKEN>`.
    A scraper is not a person, so a user's JWT is the wrong key here."""
    expected = request.app.state.metrics_token
    if not expected:
        raise HTTPException(404, "Not Found")
    sent = request.headers.get("authorization", "")
    if not hmac.compare_digest(sent.encode(), f"Bearer {expected}".encode()):
        raise HTTPException(401, "Send the metrics token.", headers={"WWW-Authenticate": "Bearer"})
    body = generate_latest(request.app.state.metrics.registry)
    return Response(body, media_type=CONTENT_TYPE_LATEST)
