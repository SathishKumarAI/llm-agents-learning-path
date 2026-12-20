import asyncio

import agent_cli.app as cli
from agent_cli.app import AgentApp
from agent_cli.settings import load_policy
from agent_cli.widgets import ApprovalScreen, TodoList, ToolPanel
from agentkit.testing import fake_model, tool_call

TODOS = [
    {"content": "Read app.py", "status": "completed"},
    {"content": "Add the flag", "status": "in_progress"},
    {"content": "Write a test", "status": "pending"},
]


def drive(tmp_path, monkeypatch, model, *lines):
    monkeypatch.setattr(cli, "get_model", lambda *a, **k: model)
    policy = load_policy(tmp_path)
    app = AgentApp(cli.make_agent("fake", tmp_path, policy), "fake", policy, tmp_path)

    async def go():
        async with app.run_test() as pilot:
            for line in lines:
                await pilot.click("#prompt")
                await pilot.press(*line, "enter")
                await app.workers.wait_for_complete()
                await pilot.pause()
                assert not isinstance(app.screen, ApprovalScreen), "plan mode must not ask"
            return (
                [p.title for p in app.query(ToolPanel)],
                str(app.query_one("#todos", TodoList).render()),
                app.query_one("#todos", TodoList).display,
                str(app.query_one("#status").render()),
                policy.plan_mode,
            )

    return asyncio.run(go())


def test_plan_mode_plans_with_todos_and_does_not_write(tmp_path, monkeypatch):
    model = fake_model(
        tool_call("write_todos", {"todos": TODOS}, "c1"),
        tool_call("write_file", {"path": "a.py", "content": "x"}, "c2"),
        "Here is the plan.",
    )
    panels, todos, shown, status, on = drive(tmp_path, monkeypatch, model, "/plan", "add a flag")
    assert on and status.startswith("PLAN MODE")
    assert shown and todos.splitlines() == [
        "[x] Read app.py",
        "[~] Add the flag",
        "[ ] Write a test",
    ]
    assert panels[1].startswith("x write_file")  # refused, with no question
    assert not (tmp_path / "a.py").exists()


def test_plan_twice_turns_plan_mode_off(tmp_path, monkeypatch):
    *_, status, on = drive(tmp_path, monkeypatch, fake_model(), "/plan", "/plan")
    assert not on and not status.startswith("PLAN MODE")


def test_the_todo_list_is_hidden_until_there_is_a_plan(tmp_path, monkeypatch):
    _, _, shown, _, _ = drive(tmp_path, monkeypatch, fake_model("Hi."), "hello")
    assert not shown


def test_agents_md_reaches_the_model(tmp_path, monkeypatch):
    (tmp_path / "AGENTS.md").write_text("Always answer in French.", encoding="utf-8")
    model = fake_model("Bonjour.")
    drive(tmp_path, monkeypatch, model, "hello")
    assert "Always answer in French." in str(model.calls[0][0].content)  # the system message
