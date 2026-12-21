"""Observability: JSON logs, the request ID, the turn line, the cost in done, and GET /metrics.

Owns: the tests of logs.py, metrics.py and the turn accounting in sse.py.
Does not own: the price table rules (tests/test_costs.py).
"""

import json
import logging

import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.messages import AIMessage

from agent_web.agent import make_agent
from agent_web.app import create_app
from agent_web.logs import JsonFormatter, clean_request_id
from agentkit.testing import ToolCallingFake, fake_model, tool_call

PASSWORD = "correct horse battery"  # a test value
SECRET_TEXT = "my private question about cookies"
SONNET = "anthropic:claude-sonnet-5-5"  # a priced name; the model itself is a scripted fake


def answer(tokens_in: int, tokens_out: int) -> AIMessage:
    usage = {"input_tokens": tokens_in, "output_tokens": tokens_out}
    usage["total_tokens"] = tokens_in + tokens_out
    return AIMessage("It is 42.", usage_metadata=usage)  # type: ignore[arg-type]


def app_for(tmp_path, *replies, models=None, **kw):
    model = fake_model(*replies) if replies else fake_model("Hi.")

    def factory(saver, web, _name):
        return make_agent(saver, web, model=model, root=tmp_path)

    embed = DeterministicFakeEmbedding(size=8)
    return create_app(factory, "", models or [SONNET], embeddings=embed, **kw)


def login(c: TestClient) -> dict[str, str]:
    c.post("/auth/register", json={"name": "ada", "password": PASSWORD})
    token = c.post("/auth/login", json={"name": "ada", "password": PASSWORD}).json()
    return {"authorization": f"Bearer {token['access_token']}"}


def lines(caplog, event: str) -> list[dict]:
    """The JSON lines of one event kind, made by the real formatter."""
    formatter = JsonFormatter()
    out = [json.loads(formatter.format(r)) for r in caplog.records if r.name == "agent_web"]
    return [line for line in out if line.get("event") == event]


def done_of(response) -> dict:
    rows = [json.loads(x[6:]) for x in response.text.splitlines() if x.startswith("data: ")]
    return next(row for row in rows if row["type"] == "done")


@pytest.fixture
def caplog_info(caplog):
    caplog.set_level(logging.INFO, logger="agent_web")
    return caplog


def test_each_request_is_one_json_line_with_the_request_id_in_and_out(tmp_path, caplog_info):
    with TestClient(app_for(tmp_path)) as c:
        mine = c.get("/healthz", headers={"x-request-id": "abc-123"})
        made = c.get("/threads")
    assert mine.headers["x-request-id"] == "abc-123"
    assert len(made.headers["x-request-id"]) == 32  # none sent: a new uuid4 hex
    rows = lines(caplog_info, "request")
    assert rows[0] | {"duration_ms": 0, "ts": ""} == {
        "ts": "", "level": "info", "logger": "agent_web", "msg": "request",
        "request_id": "abc-123", "event": "request", "method": "GET", "route": "/healthz",
        "status": 200, "duration_ms": 0, "user": "-",
    }  # fmt: skip
    assert rows[1]["status"] == 401 and rows[1]["request_id"] == made.headers["x-request-id"]


def test_a_request_id_with_a_newline_or_too_long_is_replaced():
    assert clean_request_id("ok_1.2-3") == "ok_1.2-3"
    for bad in ("a\nb", "x" * 65, "", None, '{"user":"root"}'):
        assert clean_request_id(bad) != bad and len(clean_request_id(bad)) == 32


def test_a_turn_logs_numbers_and_the_cost_but_never_text_tokens_or_passwords(tmp_path, caplog_info):
    calc = tool_call("calculator", {"expression": "6*7"}, "c1")
    with TestClient(app_for(tmp_path, calc, answer(1000, 200))) as c:
        ada = login(c)
        t = c.post("/threads", headers=ada).json()["id"]
        r = c.post(f"/threads/{t}/messages", json={"text": SECRET_TEXT}, headers=ada)
    done = done_of(r)
    assert done == {
        "type": "done", "input_tokens": 1000, "output_tokens": 200, "model": SONNET,
        "cost_usd": pytest.approx(0.004),  # 1000 x $2 + 200 x $10, for each 1M tokens
    }  # fmt: skip
    turn = lines(caplog_info, "turn")[0]
    assert turn | {"duration_ms": 0} == {
        **turn, "event": "turn", "model": SONNET, "tokens_in": 1000, "tokens_out": 200,
        "tool_calls": 1, "outcome": "done", "duration_ms": 0,
    }  # fmt: skip
    request = [x for x in lines(caplog_info, "request") if x["route"].endswith("/messages")][0]
    assert request["user"] == "ada" and request["request_id"] == turn["request_id"] != "-"
    every_line = "\n".join(JsonFormatter().format(rec) for rec in caplog_info.records)
    token = ada["authorization"].removeprefix("Bearer ")
    for private in (SECRET_TEXT, PASSWORD, token, "6*7"):
        assert private not in every_line, private


def test_a_model_with_no_price_has_no_cost_and_a_local_model_costs_0(tmp_path):
    for name, cost in (("openai:gpt-unknown", None), ("ollama:llama3.1:8b", 0.0)):
        with TestClient(app_for(tmp_path, answer(10, 10), models=[name])) as c:
            ada = login(c)
            t = c.post("/threads", headers=ada).json()["id"]
            done = done_of(c.post(f"/threads/{t}/messages", json={"text": "hi"}, headers=ada))
        assert done["cost_usd"] == cost and done["model"] == name


def test_a_failed_turn_logs_the_error_class_only(tmp_path, caplog_info):
    class Down(ToolCallingFake):
        def _generate(self, *args, **kwargs):
            raise ConnectionError(f"down while reading {SECRET_TEXT}")

    def factory(saver, web, _name):
        return make_agent(saver, web, model=Down(responses=[]), root=tmp_path)

    app = create_app(factory, "", [SONNET], embeddings=DeterministicFakeEmbedding(size=8))
    with TestClient(app) as c:
        ada = login(c)
        t = c.post("/threads", headers=ada).json()["id"]
        c.post(f"/threads/{t}/messages", json={"text": "hi"}, headers=ada)
    turn = lines(caplog_info, "turn")[0]
    assert turn["outcome"] == "error" and turn["error"] == "ConnectionError"
    assert SECRET_TEXT not in json.dumps(turn)


def test_metrics_are_off_by_default_and_need_their_own_token(tmp_path):
    # "" and not the default: a METRICS_TOKEN in the developer's .env must not change the test.
    with TestClient(app_for(tmp_path, metrics_token="")) as c:
        assert c.get("/metrics").status_code == 404
    scrape = "scrape-token-for-tests"  # a test value
    with TestClient(app_for(tmp_path, answer(1000, 200), metrics_token=scrape)) as c:
        ada = login(c)
        assert c.get("/metrics").status_code == 401
        assert c.get("/metrics", headers=ada).status_code == 401  # a user's JWT is not the key
        t = c.post("/threads", headers=ada).json()["id"]
        c.post(f"/threads/{t}/messages", json={"text": "hi"}, headers=ada)
        r = c.get("/metrics", headers={"authorization": f"Bearer {scrape}"})
    assert r.status_code == 200
    text = r.text
    assert f'agent_tokens_total{{direction="in",model="{SONNET}"}} 1000.0' in text
    assert f'agent_tokens_total{{direction="out",model="{SONNET}"}} 200.0' in text
    assert f'agent_cost_usd_total{{model="{SONNET}"}} 0.004' in text
    assert f'agent_turn_seconds_count{{model="{SONNET}"}} 1.0' in text
    route = 'route="/threads/{thread_id}/messages"'
    assert f'agent_requests_total{{method="POST",{route},status="200"}} 1.0' in text
    assert t not in text  # a thread ID is never a label: the route is the template
