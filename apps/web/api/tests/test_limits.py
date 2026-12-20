"""Limits: the token bucket, 429 with Retry-After, body and message size, and CORS.

Owns: the tests of limits.py and of the CORS setting in app.py.
Does not own: the login (test_auth.py) or the upload size rules (test_files.py).
"""

from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from agent_web.agent import make_agent
from agent_web.app import create_app
from agent_web.auth import User, current_user
from agent_web.limits import TokenBucket
from agentkit import config
from agentkit.testing import fake_model

ADA = User("u-ada", "ada")


def signed_in(tmp_path, **kw) -> TestClient:
    def factory(saver, web, _name):
        return make_agent(saver, web, model=fake_model("Hi."), root=tmp_path)

    app = create_app(factory, "", embeddings=DeterministicFakeEmbedding(size=8), **kw)
    app.dependency_overrides[current_user] = lambda: ADA
    return TestClient(app)


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_the_bucket_gives_a_burst_then_one_token_each_interval():
    clock = Clock()
    bucket = TokenBucket(burst=2, per_min=6, clock=clock)  # one token each 10 s
    assert [bucket.wait("ada"), bucket.wait("ada")] == [0.0, 0.0]
    assert bucket.wait("ada") == 10.0
    assert bucket.wait("bob") == 0.0  # each key has its own bucket
    clock.now += 4
    assert round(bucket.wait("ada"), 6) == 6.0  # a refusal takes nothing: the wait gets shorter
    clock.now += 6
    assert bucket.wait("ada") == 0.0


def test_the_bucket_drops_full_buckets_past_max_keys():
    clock = Clock()
    bucket = TokenBucket(burst=1, per_min=60, clock=clock, max_keys=3)
    for name in "abcd":
        bucket.wait(name)
    clock.now += 5  # all are full again
    bucket.wait("e")
    assert list(bucket._buckets) == ["e"]


def test_too_many_turns_get_429_with_retry_after(tmp_path):
    with signed_in(tmp_path) as c:
        t = c.post("/threads").json()["id"]
        codes = [
            c.post(f"/threads/{t}/messages", json={"text": "hi"}).status_code
            for _ in range(config.TURN_BURST)
        ]
        assert codes == [200] * config.TURN_BURST
        slow = c.post(f"/threads/{t}/messages", json={"text": "hi"})
        assert slow.status_code == 429
        assert int(slow.headers["retry-after"]) == 60 // config.TURN_PER_MIN
        assert slow.json()["detail"].startswith("Slow down. Try again in")
        assert c.get(f"/threads/{t}/messages").status_code == 200  # reads do not count


def test_password_guesses_for_one_name_get_429(tmp_path):
    with signed_in(tmp_path) as c:
        guess = {"name": "ada", "password": "wrong guess 1"}
        codes = [c.post("/auth/login", json=guess).status_code for _ in range(config.LOGIN_BURST)]
        assert codes == [401] * config.LOGIN_BURST
        assert c.post("/auth/login", json=guess).status_code == 429


def test_a_message_over_the_limit_is_422_and_a_body_over_the_limit_is_413(tmp_path):
    with signed_in(tmp_path) as c:
        t = c.post("/threads").json()["id"]
        long = c.post(f"/threads/{t}/messages", json={"text": "x" * (config.MESSAGE_MAX_CHARS + 1)})
        assert long.status_code == 422
        big = b'{"text": "' + b"x" * config.WEB_MAX_BODY_BYTES + b'"}'
        r = c.post(
            f"/threads/{t}/messages", content=big, headers={"content-type": "application/json"}
        )
        assert r.status_code == 413 and "64,000" in r.json()["detail"]


def test_a_chunked_body_with_no_length_is_411(tmp_path):
    def chunks():
        yield b'{"text": "hi"}'

    with signed_in(tmp_path) as c:
        t = c.post("/threads").json()["id"]
        r = c.post(f"/threads/{t}/messages", content=chunks())
    assert r.status_code == 411


def test_cors_is_off_by_default_and_only_listed_origins_get_the_header(tmp_path):
    ask = {"origin": "http://evil.test", "access-control-request-method": "POST"}
    with signed_in(tmp_path) as c:
        r = c.options("/threads", headers=ask)
        assert "access-control-allow-origin" not in r.headers
    with signed_in(tmp_path, cors_origins=["http://good.test"]) as c:
        evil = c.options("/threads", headers=ask)
        assert "access-control-allow-origin" not in evil.headers
        good = c.options("/threads", headers={**ask, "origin": "http://good.test"})
        assert good.status_code == 200
        assert good.headers["access-control-allow-origin"] == "http://good.test"
        plain = c.get("/threads", headers={"origin": "http://good.test"})
        assert plain.headers["access-control-allow-origin"] == "http://good.test"
