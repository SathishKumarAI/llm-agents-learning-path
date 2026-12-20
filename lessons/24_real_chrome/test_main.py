import importlib.util
from pathlib import Path

import httpx

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson24_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_separate_chrome_gives_a_debugging_endpoint_and_stops_after(tmp_path):
    with lesson.separate_chrome() as endpoint:
        assert httpx.get(f"{endpoint}/json/version", timeout=5).status_code == 200
    # After the block, the Chrome that we started is gone.
    try:
        httpx.get(f"{endpoint}/json/version", timeout=1)
        alive = True
    except httpx.TransportError:
        alive = False
    assert not alive


def test_ask_person_reads_yes_and_no(monkeypatch):
    for answer, expected in [("y", True), ("yes", True), ("n", False), ("", False)]:
        monkeypatch.setattr("builtins.input", lambda prompt, a=answer: a)
        assert lesson.ask_person("example.com") is expected


def test_the_login_page_has_a_password_field_and_an_outside_link():
    assert 'type="password"' in lesson.LOGIN
    assert "https://en.wikipedia.org/" in lesson.LOGIN
