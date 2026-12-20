import asyncio
import uuid

import pytest
from fastapi.testclient import TestClient

from agent_web.agent import make_agent
from agent_web.app import create_app
from agentkit import config
from agentkit.testing import fake_model

pytestmark = pytest.mark.skipif(not config.DATABASE_URL, reason="set DATABASE_URL to a Postgres")

# psycopg's async mode cannot use the ProactorEventLoop, Windows' default.
SELECTOR = {"loop_factory": asyncio.SelectorEventLoop}
PASSWORD = "correct horse battery"  # a test value


def login(c: TestClient, name: str, register: bool) -> dict[str, str]:
    if register:
        body = {"name": name, "password": PASSWORD}
        assert c.post("/auth/register", json=body).status_code == 201
    r = c.post("/auth/login", json={"name": name, "password": PASSWORD})
    return {"authorization": f"Bearer {r.json()['access_token']}"}


def test_the_history_the_user_and_the_owner_are_still_there_after_a_restart(tmp_path):
    name = f"ada-{uuid.uuid4().hex[:8]}"  # the database outlives the test: a new name each run
    model = fake_model("Hello, Ada.")
    app = create_app(lambda saver, web, _name: make_agent(saver, web, model=model, root=tmp_path))
    with TestClient(app, backend_options=SELECTOR) as c:
        ada = login(c, name, register=True)
        thread = c.post("/threads", headers=ada).json()["id"]
        c.post(f"/threads/{thread}/messages", json={"text": "I am Ada."}, headers=ada)
    again = create_app(lambda saver, web, _name: make_agent(saver, web, model=model, root=tmp_path))
    with TestClient(again, backend_options=SELECTOR) as c:  # a new app: a new connection
        assert c.get("/healthz").json()["history"] == "postgres"
        ada = login(c, name, register=False)  # the user is in web_users, not in memory
        texts = [m["content"] for m in c.get(f"/threads/{thread}/messages", headers=ada).json()]
        assert texts == ["I am Ada.", "Hello, Ada."]
        listed = c.get("/threads", headers=ada).json()
        assert [(t["id"], t["title"]) for t in listed] == [(thread, "I am Ada.")]
        bob = login(c, f"bob-{uuid.uuid4().hex[:8]}", register=True)
        assert c.get(f"/threads/{thread}/messages", headers=bob).status_code == 404
        assert c.get("/threads", headers=bob).json() == []
        assert c.delete(f"/threads/{thread}", headers=ada).status_code == 204
        assert c.get(f"/threads/{thread}/messages", headers=ada).status_code == 404
