import json
import sys
from pathlib import Path

import pytest
from langchain_core.tools import tool

from agentkit.agent import build_agent
from agentkit.hooks import hook_middleware, load_hooks
from agentkit.testing import fake_model, tool_call

ran: list[str] = []


@tool
def write_note(text: str) -> str:
    """Write a note."""
    ran.append(text)
    return "saved"


@pytest.fixture(autouse=True)
def clear():
    ran.clear()


def script(folder: Path, name: str, body: str) -> str:
    """Write a hook script and return the command that runs it."""
    path = folder / name
    path.write_text("import json, sys\npayload = json.load(sys.stdin)\n" + body, encoding="utf-8")
    return f'"{sys.executable}" "{path}"'


def config(event: str, command: str, matcher: str = "write_note") -> dict:
    return {event: [{"matcher": matcher, "hooks": [{"type": "command", "command": command}]}]}


def run(hooks: dict, folder: Path, text: str = "hello") -> list:
    agent = build_agent(
        fake_model(tool_call("write_note", {"text": text}), "done"),
        [write_note],
        middleware=[hook_middleware(hooks, folder)],
    )
    return agent.invoke({"messages": [("user", "go")]})["messages"]


def test_a_pre_hook_that_exits_0_lets_the_tool_run(tmp_path):
    messages = run(config("PreToolUse", script(tmp_path, "ok.py", "sys.exit(0)")), tmp_path)
    assert ran == ["hello"] and messages[2].content == "saved"


def test_a_pre_hook_that_exits_2_blocks_and_its_stderr_reaches_the_model(tmp_path):
    body = "print('no secrets here', file=sys.stderr)\nsys.exit(2)"
    messages = run(config("PreToolUse", script(tmp_path, "block.py", body)), tmp_path)
    assert ran == []
    assert messages[2].status == "error"
    assert "Blocked by hook: no secrets here" in messages[2].content
    assert messages[2].name == "write_note"  # the first version left the name empty


def test_the_hook_gets_the_tool_name_and_input_as_json(tmp_path):
    body = f"open(r'{tmp_path / 'seen.json'}', 'w').write(json.dumps(payload))"
    run(config("PreToolUse", script(tmp_path, "spy.py", body)), tmp_path, text="abc")
    seen = json.loads((tmp_path / "seen.json").read_text())
    assert seen == {
        "hook_event_name": "PreToolUse",
        "tool_name": "write_note",
        "tool_input": {"text": "abc"},
    }


def test_a_crashed_pre_hook_blocks_the_call(tmp_path):
    messages = run(
        config("PreToolUse", script(tmp_path, "crash.py", "raise SystemExit(1)")), tmp_path
    )
    assert ran == [] and "hook failed with exit 1" in messages[2].content


def test_a_pre_hook_that_times_out_blocks_the_call(tmp_path):
    hooks = config("PreToolUse", script(tmp_path, "slow.py", "import time\ntime.sleep(10)"))
    agent = build_agent(
        fake_model(tool_call("write_note", {"text": "x"}), "done"),
        [write_note],
        middleware=[hook_middleware(hooks, tmp_path, timeout_s=1)],
    )
    messages = agent.invoke({"messages": [("user", "go")]})["messages"]
    assert ran == [] and "timed out after 1 s" in messages[2].content


def test_a_hook_whose_matcher_does_not_match_does_not_run(tmp_path):
    hooks = config("PreToolUse", script(tmp_path, "block.py", "sys.exit(2)"), matcher="run_command")
    assert run(hooks, tmp_path)[2].content == "saved"


def test_a_post_hook_sees_the_result_and_exit_2_adds_feedback_for_the_model(tmp_path):
    body = "print('result was ' + payload['tool_response'], file=sys.stderr)\nsys.exit(2)"
    messages = run(config("PostToolUse", script(tmp_path, "post.py", body)), tmp_path)
    assert ran == ["hello"]
    assert messages[2].content == "saved\n\nHook feedback: result was saved"


def test_load_hooks_reads_the_hooks_key_and_expands_variables(tmp_path):
    path = tmp_path / "hooks.json"
    path.write_text(json.dumps({"hooks": config("PreToolUse", "${PY} x.py")}), encoding="utf-8")
    hooks = load_hooks(path, env={"PY": "python3"})
    assert hooks["PreToolUse"][0]["hooks"][0]["command"] == "python3 x.py"


def test_hooks_also_work_in_an_async_agent(tmp_path):
    # MCP tools need ainvoke. The first hook middleware was sync only and failed there with
    # "Asynchronous implementation of awrap_tool_call is not available".
    import asyncio

    body = "print('blocked in async', file=sys.stderr)\nsys.exit(2)"
    hooks = config("PreToolUse", script(tmp_path, "b.py", body))
    agent = build_agent(
        fake_model(tool_call("write_note", {"text": "x"}), "done"),
        [write_note],
        middleware=[hook_middleware(hooks, tmp_path)],
    )
    messages = asyncio.run(agent.ainvoke({"messages": [("user", "go")]}))["messages"]
    assert ran == [] and "Blocked by hook: blocked in async" in messages[2].content
