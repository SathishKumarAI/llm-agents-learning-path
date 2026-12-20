import asyncio
import json

import agent_cli.app as cli
from agent_cli.app import AgentApp
from agent_cli.settings import load_policy
from agent_cli.widgets import ApprovalScreen, ToolPanel
from agentkit import config
from agentkit.testing import fake_model, tool_call


def write(name: str, n: str):
    return tool_call("write_file", {"path": name, "content": "hi"}, n)


def run(tmp_path, monkeypatch, model, answers: list[str]):
    """One turn in a real app on tmp_path. Answer each question in order. Return the questions
    and the panel titles."""
    monkeypatch.setattr(cli, "get_model", lambda *a, **k: model)
    policy = load_policy(tmp_path)
    app = AgentApp(cli.make_agent("fake", tmp_path, policy), "fake", policy, tmp_path)
    asked: list[str] = []

    async def go():
        async with app.run_test() as pilot:
            await pilot.click("#prompt")
            await pilot.press("g", "o", "enter")
            for answer in answers:
                for _ in range(100):  # wait for the question to appear
                    if isinstance(app.screen, ApprovalScreen):
                        break
                    await pilot.pause(0.02)
                assert isinstance(app.screen, ApprovalScreen), "no question was asked"
                asked.append(app.screen.question.splitlines()[0])
                await pilot.press(answer)
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert not isinstance(app.screen, ApprovalScreen), "an extra question was asked"
            return [p.title for p in app.query(ToolPanel)]

    return asked, asyncio.run(go())


def test_yes_runs_the_write(tmp_path, monkeypatch):
    model = fake_model(write("a.txt", "c1"), "Done.")
    asked, panels = run(tmp_path, monkeypatch, model, ["y"])
    assert asked == ["Allow write_file?"]
    assert panels[0].startswith("ok write_file")
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "hi"


def test_no_stops_the_write_and_the_panel_shows_it(tmp_path, monkeypatch):
    model = fake_model(write("a.txt", "c1"), "OK, I did not write it.")
    _, panels = run(tmp_path, monkeypatch, model, ["n"])
    assert panels[0].startswith("x write_file")
    assert not (tmp_path / "a.txt").exists()


def test_always_is_saved_and_the_next_write_is_not_asked(tmp_path, monkeypatch):
    model = fake_model(write("a.txt", "c1"), write("b.txt", "c2"), "Both written.")
    asked, _ = run(tmp_path, monkeypatch, model, ["a"])
    assert asked == ["Allow write_file?"]  # one question for two writes
    assert (tmp_path / "b.txt").exists()
    saved = json.loads((tmp_path / config.CLI_SETTINGS_PATH).read_text(encoding="utf-8"))
    assert saved["permissions"]["allow_tools"] == ["write_file"]


def test_a_denied_command_is_refused_with_no_question(tmp_path, monkeypatch):
    # "sudo whoami" matches the sudo deny rule, and is harmless if the rule ever broke.
    model = fake_model(tool_call("run_command", {"command": "sudo whoami"}, "c1"), "Refused.")
    asked, panels = run(tmp_path, monkeypatch, model, [])
    assert asked == [] and panels[0].startswith("x run_command")
