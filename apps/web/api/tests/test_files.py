import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from agent_web.agent import make_agent
from agent_web.app import create_app
from agent_web.auth import User, current_user
from agent_web.files import UploadError, check_upload
from agentkit import config
from agentkit.testing import fake_model, tool_call

NOTES = (
    b"# Trip\n\n## Packing\n\nBring 3 boxes of 12 cookies.\n\n## Travel\n\nThe bus leaves at 7.\n"
)

ADA = User("u-ada", "ada")  # the login has its own tests: test_auth.py


def signed_in(app) -> TestClient:
    """A client that is signed in as ADA, so a test can focus on its own job."""
    app.dependency_overrides[current_user] = lambda: ADA
    return TestClient(app)


def thread(c: TestClient) -> str:
    """A new thread of ADA's. A thread ID that no one made gets a 404."""
    return c.post("/threads").json()["id"]


def client(tmp_path, model) -> TestClient:
    def factory(saver, web, _name):
        return make_agent(saver, web, model=model, root=tmp_path)

    return signed_in(create_app(factory, "", embeddings=DeterministicFakeEmbedding(size=8)))


def upload(c: TestClient, thread: str, name: str, data: bytes, kind: str = "text/markdown"):
    return c.post(f"/threads/{thread}/files", files={"file": (name, data, kind)})


def tool_results(response) -> list[dict]:
    lines = response.text.splitlines()
    data = [json.loads(line.removeprefix("data: ")) for line in lines if line.startswith("data: ")]
    return [d for d in data if d["type"] == "tool_result"]


def test_an_upload_is_listed_and_search_files_finds_it_with_its_source(tmp_path):
    model = fake_model(tool_call("search_files", {"query": "cookies"}, "s1"), "36 cookies.")
    with client(tmp_path, model) as c:
        t1 = thread(c)
        r = upload(c, t1, "notes.md", NOTES)
        assert r.status_code == 201
        assert r.json() == {"name": "notes.md", "chunks": 2, "chars": len(NOTES)}
        assert c.get(f"/threads/{t1}/files").json() == [r.json()]
        result = tool_results(c.post(f"/threads/{t1}/messages", json={"text": "cookies?"}))[0]
    assert not result["error"]
    assert "Bring 3 boxes of 12 cookies." in result["content"]
    assert "(source: notes.md > Packing)" in result["content"]


def test_each_thread_searches_only_its_own_files(tmp_path):
    model = fake_model(tool_call("search_files", {"query": "cookies"}, "s1"), "None.")
    with client(tmp_path, model) as c:
        t1, t2 = thread(c), thread(c)
        upload(c, t1, "notes.md", NOTES)
        result = tool_results(c.post(f"/threads/{t2}/messages", json={"text": "cookies?"}))[0]
        assert c.get(f"/threads/{t2}/files").json() == []
    assert "No files are attached" in result["content"]
    assert "cookies" not in result["content"].lower()


def test_deleting_a_thread_drops_its_files(tmp_path):
    with client(tmp_path, fake_model("ok")) as c:
        t1 = thread(c)
        upload(c, t1, "notes.md", NOTES)
        c.delete(f"/threads/{t1}")
        assert c.get(f"/threads/{t1}/files").status_code == 404  # the thread is gone
        assert c.app.state.web.files.listed(t1) == []  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("name", "data", "status"),
    [
        ("photo.png", b"\x89PNG\r\n", 415),  # not on the type list
        ("fake.md", b"\xff\xfe\x00\x00 binary", 415),  # the name says text; the bytes do not
        ("nul.txt", b"a\x00b", 415),
        ("empty.md", b"  \n", 422),
        ("big.txt", b"x" * (config.UPLOAD_MAX_BYTES + 1), 413),
    ],
)
def test_an_upload_that_breaks_a_rule_is_refused_with_the_reason(tmp_path, name, data, status):
    with client(tmp_path, fake_model("ok")) as c:
        t1 = thread(c)
        r = upload(c, t1, name, data)
        assert r.status_code == status, r.text
        assert c.get(f"/threads/{t1}/files").json() == []


def test_a_body_far_over_the_limit_is_refused_before_it_is_read(tmp_path):
    with client(tmp_path, fake_model("ok")) as c:
        t1 = thread(c)
        big = b"x" * (config.UPLOAD_MAX_BYTES + config.UPLOAD_FORM_OVERHEAD + 1)
        assert upload(c, t1, "big.md", big).status_code == 413


def test_the_same_name_twice_is_refused(tmp_path):
    with client(tmp_path, fake_model("ok")) as c:
        t1 = thread(c)
        assert upload(c, t1, "notes.md", NOTES).status_code == 201
        assert upload(c, t1, "notes.md", NOTES).status_code == 409


def test_a_path_in_the_file_name_is_only_a_label_and_never_a_path():
    assert check_upload("../../etc/notes.md", b"hi")[0] == "notes.md"
    assert check_upload("C:\\Users\\x\\notes.md", b"hi")[0] == "notes.md"
    assert check_upload("a<script>.md", b"hi")[0] == "a_script_.md"
    with pytest.raises(UploadError):
        check_upload("notes.md.exe", b"hi")


def test_a_failing_embedding_model_is_a_502_with_the_cause(tmp_path):
    class Down(DeterministicFakeEmbedding):
        async def aembed_documents(self, texts):
            raise ConnectionError("embedding server is down")

    def factory(saver, web, _name):
        return make_agent(saver, web, model=fake_model("ok"), root=tmp_path)

    with signed_in(create_app(factory, "", embeddings=Down(size=8))) as c:
        t1 = thread(c)
        r = upload(c, t1, "notes.md", NOTES)
        assert r.status_code == 502 and "embedding server is down" in r.json()["detail"]
        assert c.get(f"/threads/{t1}/files").json() == []
