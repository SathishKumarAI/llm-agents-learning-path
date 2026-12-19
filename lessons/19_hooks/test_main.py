import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from agentkit.testing import fake_model, tool_call

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson19_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

HOOKS = Path(__file__).with_name("hooks")


def hook(name: str, payload: dict, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOKS / name)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=cwd,
    )


@pytest.mark.parametrize(
    ("content", "blocked"),
    [
        ("API_KEY = 'sk-live-4f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c'", True),
        ("AWS = 'AKIAABCDEFGHIJKLMNOP'", True),
        ("-----BEGIN OPENSSH PRIVATE KEY-----", True),
        ("API_KEY = os.environ['API_KEY']", False),
    ],
)
def test_block_secrets(tmp_path, content, blocked):
    done = hook("block_secrets.py", {"tool_input": {"path": "s.py", "content": content}}, tmp_path)
    assert (done.returncode == 2) is blocked
    assert "sk-live" not in done.stderr and "AKIA" not in done.stderr  # the secret is never echoed


def test_format_python_reformats_and_says_so(tmp_path):
    (tmp_path / "calc.py").write_text("def add(a,b):return a+b\n", encoding="utf-8")
    done = hook("format_python.py", {"tool_input": {"path": "calc.py"}}, tmp_path)
    assert done.returncode == 2 and "reformatted" in done.stderr
    assert (tmp_path / "calc.py").read_text() == "def add(a, b):\n    return a + b\n"


def test_format_python_is_silent_for_a_file_that_is_already_formatted(tmp_path):
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    assert hook("format_python.py", {"tool_input": {"path": "ok.py"}}, tmp_path).returncode == 0


def test_log_calls_appends_one_json_line(tmp_path):
    payload = {"tool_name": "read_file", "tool_input": {"path": "a"}, "tool_response": "x" * 500}
    hook("log_calls.py", payload, tmp_path)
    line = json.loads((tmp_path / ".agent" / "tool-log.jsonl").read_text())
    assert line["tool"] == "read_file" and len(line["result"]) == 200


def test_the_agent_cannot_write_a_secret_and_its_python_is_formatted(tmp_path):
    secret = {
        "path": "settings.py",
        "content": "KEY = 'sk-live-4f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c'\n",
    }
    code = {"path": "calc.py", "content": "def add(a,b):return a+b\n"}
    model = fake_model(
        tool_call("write_file", secret, "c1"), tool_call("write_file", code, "c2"), "ok"
    )
    lesson.make_agent(model, tmp_path).invoke({"messages": [("user", "go")]})

    assert not (tmp_path / "settings.py").exists()
    assert (tmp_path / "calc.py").read_text() == "def add(a, b):\n    return a + b\n"
    assert len((tmp_path / ".agent" / "tool-log.jsonl").read_text().splitlines()) == 1
