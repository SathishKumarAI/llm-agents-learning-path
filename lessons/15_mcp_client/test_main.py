import asyncio
import importlib.util
import sys
from pathlib import Path

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson15_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

# The test echo server needs no download, so CI can run these tests.
ECHO = Path(__file__).parents[2] / "tests" / "fixtures" / "echo_server.py"
ECHO_SERVERS = {"echo": {"command": sys.executable, "args": [str(ECHO)], "transport": "stdio"}}


def test_the_lesson_server_is_started_over_stdio_with_uvx():
    server = lesson.SERVERS["time"]
    assert (server["command"], server["transport"]) == ("uvx", "stdio")


def test_a_new_session_for_each_call_is_slower_than_one_open_session():
    new, open_ = asyncio.run(lesson.session_cost(ECHO_SERVERS, {"text": "x"}))
    assert new > 5 * open_
