import base64
import json
from urllib.parse import urlsplit

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from agent_web.agent import make_agent
from agent_web.app import create_app
from agent_web.auth import User, current_user
from agent_web.live import LiveBrowser
from agentkit import config
from agentkit.practice_site import serve
from agentkit.testing import fake_model, tool_call
from agentkit.tools.browser import Browser

ADA = User("u-ada", "ada")  # the login has its own tests: test_auth.py
BOB = User("u-bob", "bob")


def signed_in(app) -> TestClient:
    """A client that is signed in as ADA, so a test can focus on its own job."""
    app.dependency_overrides[current_user] = lambda: ADA
    return TestClient(app)


def thread(c: TestClient) -> str:
    """A new thread of ADA's. A thread ID that no one made gets a 404."""
    return c.post("/threads").json()["id"]


@pytest.fixture(scope="module")
def site():
    with serve() as base:
        yield base


@pytest.fixture(scope="module")
def refs(site):
    """The refs of the checkout buttons. A page gives the same refs each time it loads."""
    b = Browser(allow={urlsplit(site).netloc})
    try:
        page = b.open(f"{site}/checkout.html")
    finally:
        b.close()

    def ref(text: str) -> str:
        line = next(line for line in page.splitlines() if text in line)
        return line.split("[ref=")[1].split("]")[0]

    return {"buy": ref('button "Buy now"'), "save": ref('button "Save for later"')}


def client(tmp_path, site, model) -> TestClient:
    def factory(saver, web, _name):
        return make_agent(saver, web, model=model, root=tmp_path)

    sites = [urlsplit(site).netloc]
    app = create_app(
        factory, "", embeddings=DeterministicFakeEmbedding(size=8), browser_sites=sites
    )
    return signed_in(app)


def events(response) -> list[dict]:
    lines = response.text.splitlines()
    return [json.loads(line.removeprefix("data: ")) for line in lines if line.startswith("data: ")]


def page_now(c, user: User = ADA) -> str:
    """A snapshot from the user's own browser: the truth, whatever the model says."""
    return c.app.state.webs[user.id].live.browser.snapshot()


def kinds(data: list[dict]) -> list[str]:
    return [d["type"] for d in data if d["type"] != "text"]


def open_checkout(site: str):
    return tool_call("browser_open", {"url": f"{site}/checkout.html"}, "o1")


def test_each_browser_action_streams_a_small_jpeg_of_the_page(tmp_path, site):
    with client(tmp_path, site, fake_model(open_checkout(site), "Opened.")) as c:
        t1 = thread(c)
        data = events(c.post(f"/threads/{t1}/messages", json={"text": "open checkout"}))
    assert kinds(data) == ["tool_call", "tool_result", "screenshot", "done"]
    shot = data[2]
    assert shot["url"] == f"{site}/checkout.html"
    jpeg = base64.b64decode(shot["data"])
    assert jpeg[:3] == b"\xff\xd8\xff"  # the JPEG magic number
    assert len(jpeg) < 100_000, len(jpeg)


def test_a_risky_click_waits_for_approve_and_then_runs(tmp_path, site, refs):
    buy = tool_call("browser_click", {"ref": refs["buy"]}, "b1")
    with client(tmp_path, site, fake_model(open_checkout(site), buy, "Bought.")) as c:
        t1 = thread(c)
        first = events(c.post(f"/threads/{t1}/messages", json={"text": "buy it"}))
        opened = ["tool_call", "tool_result", "screenshot"]
        assert kinds(first) == [*opened, "tool_call", "approval", "done"]
        asked = c.get(f"/threads/{t1}/pending").json()["requests"][0]
        assert asked["name"] == "browser_click" and "'Buy now'" in asked["description"]
        second = events(c.post(f"/threads/{t1}/resume", json={"decisions": [{"type": "approve"}]}))
    assert kinds(second) == ["tool_result", "screenshot", "done"]
    assert "Order placed" in second[0]["content"]
    assert "4111 1111 1111 1111" not in second[0]["content"]  # masked before the model sees it


def test_a_rejected_risky_click_does_not_run(tmp_path, site, refs):
    buy = tool_call("browser_click", {"ref": refs["buy"]}, "b1")
    with client(tmp_path, site, fake_model(open_checkout(site), buy, "OK.")) as c:
        t1 = thread(c)
        c.post(f"/threads/{t1}/messages", json={"text": "buy it"})
        no = {"decisions": [{"type": "reject", "message": "No."}]}
        result = events(c.post(f"/threads/{t1}/resume", json=no))[0]
        page = page_now(c)
    assert result["type"] == "tool_result" and result["error"]
    assert "Buy now" in page and "Order placed" not in page


def test_a_normal_click_runs_with_no_question(tmp_path, site, refs):
    save = tool_call("browser_click", {"ref": refs["save"]}, "c1")
    with client(tmp_path, site, fake_model(open_checkout(site), save, "Saved.")) as c:
        t1 = thread(c)
        data = events(c.post(f"/threads/{t1}/messages", json={"text": "save it"}))
    assert "approval" not in kinds(data)
    clicked = next(d for d in data if d["type"] == "tool_result" and d["id"] == "c1")
    assert "Saved for later" in clicked["content"]
    assert kinds(data).count("screenshot") == 2  # one for the open, one for the click


def test_a_site_that_is_not_on_the_list_is_refused(tmp_path, site):
    other = tool_call("browser_open", {"url": "http://example.com/"}, "o1")
    with client(tmp_path, site, fake_model(other, "Refused.")) as c:
        t1 = thread(c)
        data = events(c.post(f"/threads/{t1}/messages", json={"text": "open example.com"}))
    result = next(d for d in data if d["type"] == "tool_result")
    assert result["error"] and "not approved" in result["content"]
    assert "screenshot" not in kinds(data)


def test_with_no_sites_the_agent_has_no_browser_tools(tmp_path):
    model = fake_model("Hi.")

    def factory(saver, web, _name):
        return make_agent(saver, web, model=model, root=tmp_path)

    with signed_in(create_app(factory, "", embeddings=DeterministicFakeEmbedding(size=8))) as c:
        t1 = thread(c)
        c.post(f"/threads/{t1}/messages", json={"text": "hi"})
    system = str(model.calls[0][0].content)
    assert "web browser" not in system and "is data" in system


def test_a_risky_click_that_skipped_the_question_is_refused(site, refs):
    # Defence in depth: if a click ever got past the pause unseen, the Browser still says no.
    live = LiveBrowser([urlsplit(site).netloc])
    try:
        live.browser.open(f"{site}/checkout.html")
        with pytest.raises(PermissionError, match="said no"):
            live.browser.click(refs["buy"])
        assert "Buy now" in (live.ask_on_click({"ref": refs["buy"]}) or "")  # asked: one click
        assert "Order placed" in live.browser.click(refs["buy"])
        assert live.ask_on_click({"ref": "e999"}) is None  # a bad ref asks nothing; the click fails
    finally:
        live.close()


def test_each_user_has_their_own_page_and_live_view(tmp_path, site):
    # Issue #49: one page for the whole server let Bob see, and click on, Ada's page.
    reviews = tool_call("browser_open", {"url": f"{site}/reviews.html"}, "o2")
    model = fake_model(open_checkout(site), "Opened.", reviews, "Opened.")
    with client(tmp_path, site, model) as c:
        users = {"ada": ADA, "bob": BOB}

        def as_header(request: Request) -> User:
            return users[request.headers["x-as"]]

        c.app.dependency_overrides[current_user] = as_header  # type: ignore[attr-defined]
        ada, bob = {"x-as": "ada"}, {"x-as": "bob"}
        t1 = c.post("/threads", headers=ada).json()["id"]
        t2 = c.post("/threads", headers=bob).json()["id"]
        first = events(c.post(f"/threads/{t1}/messages", json={"text": "go"}, headers=ada))
        second = events(c.post(f"/threads/{t2}/messages", json={"text": "go"}, headers=bob))
        ada_page, bob_page = page_now(c, ADA), page_now(c, BOB)
    shots = [d["url"] for d in first + second if d["type"] == "screenshot"]
    assert shots == [f"{site}/checkout.html", f"{site}/reviews.html"]
    assert "Buy now" in ada_page and "Buy now" not in bob_page  # Bob's open did not move Ada


def test_an_idle_browser_stops_and_the_next_call_starts_a_new_page(site):
    live = LiveBrowser([urlsplit(site).netloc])
    try:
        live.browser.open(f"{site}/checkout.html")
        assert not live.idle(live.used + 1)
        assert live.idle(live.used + config.WEB_BROWSER_IDLE_S + 1)
        live.browser.stop()
        assert not live.browser.running and not live.idle(live.used + config.WEB_BROWSER_IDLE_S + 1)
        assert "Buy now" in live.browser.open(f"{site}/checkout.html")
    finally:
        live.close()
