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


def test_the_history_is_still_there_after_the_app_restarts(tmp_path):
    thread = uuid.uuid4().hex
    model = fake_model("Hello, Ada.")
    app = create_app(lambda saver, web, _name: make_agent(saver, web, model=model, root=tmp_path))
    with TestClient(app, backend_options=SELECTOR) as c:
        c.post(f"/threads/{thread}/messages", json={"text": "I am Ada."})
    again = create_app(lambda saver, web, _name: make_agent(saver, web, model=model, root=tmp_path))
    with TestClient(again, backend_options=SELECTOR) as c:  # a new app: a new connection
        assert c.get("/healthz").json()["history"] == "postgres"
        texts = [m["content"] for m in c.get(f"/threads/{thread}/messages").json()]
        assert texts == ["I am Ada.", "Hello, Ada."]
        assert {"id": thread, "title": "I am Ada."}.items() <= c.get("/threads").json()[0].items()
        c.delete(f"/threads/{thread}")
        assert c.get(f"/threads/{thread}/messages").json() == []
