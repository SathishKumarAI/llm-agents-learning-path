"""Login and isolation: a real register and login, tokens, and two users who never see each other.

Owns: the tests of auth.py, accounts.py (memory) and the owner check in checks.py.
Does not own: the rate and size limits (test_limits.py) or the Postgres tables (test_postgres.py).
"""

import time

import jwt
import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from agent_web.agent import make_agent
from agent_web.app import create_app
from agent_web.auth import Tokens, User, current_user
from agent_web.auth import router as auth_router
from agent_web.checks import own_thread
from agentkit.testing import fake_model, tool_call

PASSWORD = "correct horse battery"  # a test value


def app_for(tmp_path, model=None, **kw):
    model = model or fake_model("Hi.")

    def factory(saver, web, _name):
        return make_agent(saver, web, model=model, root=tmp_path)

    return create_app(factory, "", embeddings=DeterministicFakeEmbedding(size=8), **kw)


def login(c: TestClient, name: str) -> dict[str, str]:
    """Register `name`, log in, and return the header for the token."""
    assert c.post("/auth/register", json={"name": name, "password": PASSWORD}).status_code == 201
    r = c.post("/auth/login", json={"name": name, "password": PASSWORD})
    assert r.status_code == 200, r.text
    assert r.json()["token_type"] == "bearer" and r.json()["expires_in"] == 900
    return {"authorization": f"Bearer {r.json()['access_token']}"}


def test_register_then_login_gives_a_token_that_opens_the_thread_routes(tmp_path):
    with TestClient(app_for(tmp_path)) as c:
        ada = login(c, "ada")
        made = c.post("/threads", headers=ada)
        assert made.status_code == 201
        assert c.get("/threads", headers=ada).json() == []
        assert c.get("/models", headers=ada).status_code == 200


def test_no_token_a_bad_token_and_an_expired_token_are_401(tmp_path, jwt_secret):
    with TestClient(app_for(tmp_path)) as c:
        none = c.get("/threads")
        assert none.status_code == 401 and none.headers["www-authenticate"] == "Bearer"
        assert none.json()["detail"] == "Log in first."
        bad = c.get("/threads", headers={"authorization": "Bearer not.a.token"})
        assert bad.status_code == 401
        old = Tokens(jwt_secret).issue(User("u1", "ada"), now=time.time() - 901)
        late = c.get("/threads", headers={"authorization": f"Bearer {old}"})
        assert late.status_code == 401 and "session ended" in late.json()["detail"]
        assert c.get("/healthz").status_code == 200  # the health check needs no login


def test_a_token_signed_with_another_secret_or_with_alg_none_is_refused(tmp_path):
    claims = {"sub": "u1", "name": "ada", "iat": int(time.time()), "exp": int(time.time()) + 60}
    forged = jwt.encode(claims, "another secret that is long enough 123", algorithm="HS256")
    unsigned = jwt.encode(claims, "", algorithm="none")
    with TestClient(app_for(tmp_path)) as c:
        for token in (forged, unsigned):
            r = c.get("/threads", headers={"authorization": f"Bearer {token}"})
            assert r.status_code == 401


def test_a_wrong_password_and_an_unknown_name_get_the_same_401(tmp_path):
    with TestClient(app_for(tmp_path)) as c:
        login(c, "ada")
        wrong = c.post("/auth/login", json={"name": "ada", "password": "x" * 12})
        nobody = c.post("/auth/login", json={"name": "bob", "password": "x" * 12})
    assert wrong.status_code == nobody.status_code == 401
    assert wrong.json() == nobody.json() == {"detail": "Wrong name or password."}


def test_register_refuses_a_taken_name_a_short_password_and_can_be_off(tmp_path):
    with TestClient(app_for(tmp_path)) as c:
        login(c, "ada")
        again = c.post("/auth/register", json={"name": "ada", "password": PASSWORD})
        assert again.status_code == 409
        short = c.post("/auth/register", json={"name": "bob", "password": "short"})
        assert short.status_code == 422
        upper = c.post("/auth/register", json={"name": "Bob", "password": PASSWORD})
        assert upper.status_code == 422  # lower case only: no "Ada" beside "ada"
    with TestClient(app_for(tmp_path, allow_register=False)) as c:
        off = c.post("/auth/register", json={"name": "ada", "password": PASSWORD})
        assert off.status_code == 403


def test_the_password_is_stored_as_an_argon2id_hash_only(tmp_path):
    with TestClient(app_for(tmp_path)) as c:
        login(c, "ada")
        account = c.app.state.accounts.users["ada"]  # type: ignore[attr-defined]
    assert account.password_hash.startswith("$argon2id$")
    assert PASSWORD not in account.password_hash


def test_a_missing_or_short_secret_stops_the_app_at_create(tmp_path):
    for secret in ("", "short"):
        with pytest.raises(ValueError, match="JWT_SECRET"):
            app_for(tmp_path, jwt_secret=secret)


def test_two_users_never_see_or_touch_each_others_threads(tmp_path):
    write = tool_call("write_file", {"path": "a.txt", "content": "hi"}, "w1")
    with TestClient(app_for(tmp_path, fake_model(write, "Done."))) as c:
        ada, bob = login(c, "ada"), login(c, "bob")
        t = c.post("/threads", headers=ada).json()["id"]
        c.post(f"/threads/{t}/messages", json={"text": "write a.txt"}, headers=ada)  # paused
        yes = {"decisions": [{"type": "approve"}]}
        bob_tries = [
            c.get(f"/threads/{t}/messages", headers=bob),
            c.get(f"/threads/{t}/pending", headers=bob),
            c.get(f"/threads/{t}/files", headers=bob),
            c.post(f"/threads/{t}/messages", json={"text": "hi"}, headers=bob),
            c.post(f"/threads/{t}/resume", json=yes, headers=bob),
            c.post(f"/threads/{t}/files", files={"file": ("a.md", b"hi")}, headers=bob),
            c.delete(f"/threads/{t}", headers=bob),
        ]
        # 404, the same as a thread that does not exist: bob cannot learn that the ID is real.
        assert [r.status_code for r in bob_tries] == [404] * 7
        assert c.get("/threads/no-such-id/messages", headers=bob).json() == bob_tries[0].json()
        assert c.get("/threads", headers=bob).json() == []
        assert [row["id"] for row in c.get("/threads", headers=ada).json()] == [t]
        assert len(c.get(f"/threads/{t}/pending", headers=ada).json()["requests"]) == 1
    assert not any(tmp_path.rglob("a.txt"))  # bob's resume did not run ada's write


def test_a_user_cannot_read_a_file_that_another_user_wrote(tmp_path):
    # Issue #50: all users had one WEB_FILES_ROOT, and a read runs with no question.
    write = tool_call("write_file", {"path": "a.txt", "content": "ada's secret"}, "w1")
    read = tool_call("read_file", {"path": "a.txt"}, "r1")
    steal = tool_call("read_file", {"path": f"../{'x' * 32}/a.txt"}, "r2")
    model = fake_model(write, "Done.", read, steal, "Not found.")
    with TestClient(app_for(tmp_path, model)) as c:
        ada, bob = login(c, "ada"), login(c, "bob")
        ada_id = c.app.state.accounts.users["ada"].id  # type: ignore[attr-defined]
        steal.tool_calls[0]["args"]["path"] = f"../{ada_id}/a.txt"
        t1 = c.post("/threads", headers=ada).json()["id"]
        c.post(f"/threads/{t1}/messages", json={"text": "write a.txt"}, headers=ada)
        yes = {"decisions": [{"type": "approve"}]}
        c.post(f"/threads/{t1}/resume", json=yes, headers=ada)
        t2 = c.post("/threads", headers=bob).json()["id"]
        r = c.post(f"/threads/{t2}/messages", json={"text": "read a.txt"}, headers=bob)
    assert "ada's secret" not in r.text
    results = [line for line in r.text.splitlines() if '"tool_result"' in line]
    assert len(results) == 2 and all('"error": true' in line for line in results), results
    assert (tmp_path / ada_id / "a.txt").read_text(encoding="utf-8") == "ada's secret"


def test_every_route_needs_a_login_and_every_thread_route_checks_the_owner(tmp_path):
    public = {"/healthz", "/auth/register", "/auth/login", "/metrics"}  # /metrics: its own token

    def calls(dependant) -> set:
        found = {dependant.call}
        for sub in dependant.dependencies:
            found |= calls(sub)
        return found

    # FastAPI 0.168 keeps an included router as one entry of app.routes: add its routes here.
    every = [*app_for(tmp_path).routes, *auth_router.routes]
    routes = [r for r in every if isinstance(r, APIRoute)]
    assert len(routes) == 14
    for route in routes:
        used = calls(route.dependant)
        if route.path not in public:
            assert current_user in used, f"{route.path} has no login"
        if "{thread_id}" in route.path:
            assert own_thread in used, f"{route.path} has no owner check"
