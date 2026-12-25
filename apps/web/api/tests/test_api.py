import json

from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from agent_web.agent import make_agent
from agent_web.app import create_app
from agent_web.auth import User, current_user
from agent_web.threads import title_of
from agentkit.testing import ToolCallingFake, fake_model, tool_call

FAKE_EMBEDDINGS = DeterministicFakeEmbedding(size=8)  # no Ollama in a test

ADA = User("u-ada", "ada")  # the login has its own tests: test_auth.py


def signed_in(app) -> TestClient:
    """A client that is signed in as ADA, so a test can focus on its own job."""
    app.dependency_overrides[current_user] = lambda: ADA
    return TestClient(app)


def thread(c: TestClient) -> str:
    """A new thread of ADA's. A thread ID that no one made gets a 404."""
    return c.post("/threads").json()["id"]


def client(tmp_path, model) -> TestClient:
    """The real web agent on tmp_path, a scripted model, history in memory."""

    def factory(saver, web, _name):
        return make_agent(saver, web, model=model, root=tmp_path)

    return signed_in(create_app(factory, "", embeddings=FAKE_EMBEDDINGS))


def events(response) -> list[dict]:
    """The data of each server-sent event, in order. Checks that `event:` names the same type."""
    lines = response.text.splitlines()
    names = [line.removeprefix("event: ") for line in lines if line.startswith("event: ")]
    data = [json.loads(line.removeprefix("data: ")) for line in lines if line.startswith("data: ")]
    assert names == [d["type"] for d in data]
    return data


def kinds(data: list[dict]) -> list[str]:
    out = [d["type"] for d in data]
    return [k for i, k in enumerate(out) if k != "text" or out[i - 1 : i] != ["text"]]


def write(name: str):
    return tool_call("write_file", {"path": name, "content": "hi"}, "w1")


def test_healthz_says_ok_and_that_history_is_in_memory(tmp_path):
    with client(tmp_path, fake_model("x")) as c:
        assert c.get("/healthz").json() == {"status": "ok", "history": "memory"}


def test_a_message_streams_the_tool_call_its_result_the_text_and_done(tmp_path):
    model = fake_model(tool_call("calculator", {"expression": "6*7"}, "c1"), "It is 42.")
    with client(tmp_path, model) as c:
        t1 = thread(c)
        r = c.post(f"/threads/{t1}/messages", json={"text": "6*7?"})
    assert r.headers["content-type"].startswith("text/event-stream")
    data = events(r)
    assert kinds(data) == ["tool_call", "tool_result", "text", "done"]
    call = {"type": "tool_call", "id": "c1", "name": "calculator", "args": {"expression": "6*7"}}
    assert data[0] == call
    assert data[1] == {"type": "tool_result", "id": "c1", "content": "42", "error": False}
    assert "".join(d["text"] for d in data if d["type"] == "text") == "It is 42."


def test_a_write_pauses_and_the_resume_runs_it_with_no_second_tool_call(tmp_path):
    with client(tmp_path, fake_model(write("a.txt"), "Done.")) as c:
        t1 = thread(c)
        first = events(c.post(f"/threads/{t1}/messages", json={"text": "write a.txt"}))
        assert kinds(first) == ["tool_call", "approval", "done"]
        assert first[1]["requests"][0]["name"] == "write_file"
        assert not (tmp_path / ADA.id / "a.txt").exists()
        second = events(c.post(f"/threads/{t1}/resume", json={"decisions": [{"type": "approve"}]}))
    # A new request has no memory of the first; the IDs come from the saved thread.
    assert kinds(second) == ["tool_result", "text", "done"]
    assert (tmp_path / ADA.id / "a.txt").read_text(encoding="utf-8") == "hi"


def test_a_reject_does_not_write_and_the_model_is_told_why(tmp_path):
    model = fake_model(write("a.txt"), "OK, I did not write it.")
    with client(tmp_path, model) as c:
        t1 = thread(c)
        c.post(f"/threads/{t1}/messages", json={"text": "write a.txt"})
        no = {"decisions": [{"type": "reject", "message": "Not today."}]}
        result = events(c.post(f"/threads/{t1}/resume", json=no))[0]
    assert result["type"] == "tool_result" and result["error"]
    assert not (tmp_path / ADA.id / "a.txt").exists()
    assert any("Not today." in str(m.content) for m in model.calls[-1])


def test_the_wrong_request_for_the_thread_state_is_refused_before_the_stream(tmp_path):
    with client(tmp_path, fake_model(write("a.txt"), "Done.")) as c:
        t1, t2 = thread(c), thread(c)
        yes = {"decisions": [{"type": "approve"}]}
        assert c.post(f"/threads/{t1}/resume", json=yes).status_code == 409  # nothing paused
        c.post(f"/threads/{t1}/messages", json={"text": "write a.txt"})
        assert c.post(f"/threads/{t1}/messages", json={"text": "hi"}).status_code == 409  # paused
        two = {"decisions": [{"type": "approve"}, {"type": "approve"}]}
        assert c.post(f"/threads/{t1}/resume", json=two).status_code == 422  # one call is paused
        assert c.post(f"/threads/{t2}/messages", json={"text": ""}).status_code == 422


def test_threads_are_listed_newest_first_with_the_first_question_as_title(tmp_path):
    with client(tmp_path, fake_model("One.", "Two.")) as c:
        a, b = c.post("/threads").json()["id"], c.post("/threads").json()["id"]
        assert a != b and c.get("/threads").json() == []  # saved from the first message on
        c.post(f"/threads/{a}/messages", json={"text": "First chat"})
        c.post(f"/threads/{b}/messages", json={"text": "Second chat"})
        listed = c.get("/threads").json()
        assert [(t["id"], t["title"]) for t in listed] == [(b, "Second chat"), (a, "First chat")]
        assert c.get(f"/threads/{a}/messages").json() == [
            {"role": "human", "content": "First chat"},
            {"role": "ai", "content": "One."},
        ]
        assert c.delete(f"/threads/{a}").status_code == 204
        assert [t["id"] for t in c.get("/threads").json()] == [b]
        assert c.get(f"/threads/{a}/messages").status_code == 404  # gone, owner and all


def test_a_model_failure_arrives_as_an_error_event_not_a_crash(tmp_path):
    class Down(ToolCallingFake):
        def _generate(self, *args, **kwargs):
            raise ConnectionError("model server is down")

    with client(tmp_path, Down(responses=[])) as c:
        t1 = thread(c)
        data = events(c.post(f"/threads/{t1}/messages", json={"text": "hi"}))
    assert data == [{"type": "error", "message": "model server is down"}]


def test_a_long_first_question_is_cut_for_the_title():
    from langchain_core.messages import HumanMessage

    title = title_of([HumanMessage("x" * 100)])
    assert len(title) == 60 and title.endswith("...")
    assert title_of([]) == ""


def test_the_model_picker_lists_the_models_and_a_message_uses_the_one_it_names(tmp_path):
    made: list[str] = []

    def factory(saver, web, name):
        made.append(name)
        return make_agent(saver, web, model=fake_model(f"I am {name}."), root=tmp_path)

    with signed_in(create_app(factory, "", ["fake:a", "fake:b"], FAKE_EMBEDDINGS)) as c:
        t1 = thread(c)
        assert c.get("/models").json() == ["fake:a", "fake:b"]
        first = events(c.post(f"/threads/{t1}/messages", json={"text": "hi"}))
        second = events(c.post(f"/threads/{t1}/messages", json={"text": "hi", "model": "fake:b"}))
        bad = c.post(f"/threads/{t1}/messages", json={"text": "hi", "model": "x"})
        assert bad.status_code == 422
    assert first[0]["text"] + second[0]["text"] == "I am fake:a.I am fake:b."
    # The first reads thread state; then one agent for each user and model, at its first use.
    assert made == ["fake:a", "fake:a", "fake:b"]


def test_pending_shows_the_paused_call_so_a_reload_can_show_the_approval_card(tmp_path):
    with client(tmp_path, fake_model(write("a.txt"), "Done.")) as c:
        t1 = thread(c)
        assert c.get(f"/threads/{t1}/pending").json() == {"requests": []}
        c.post(f"/threads/{t1}/messages", json={"text": "write a.txt"})
        asked = c.get(f"/threads/{t1}/pending").json()["requests"]  # a new request, as after reload
        assert [(r["name"], r["args"]) for r in asked] == [
            ("write_file", {"path": "a.txt", "content": "hi"})
        ]
        c.post(f"/threads/{t1}/resume", json={"decisions": [{"type": "approve"}]})
        assert c.get(f"/threads/{t1}/pending").json() == {"requests": []}
