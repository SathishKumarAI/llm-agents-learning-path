import asyncio

from langgraph.checkpoint.memory import InMemorySaver

from agent_cli.app import AgentApp
from agent_cli.widgets import AssistantMessage, ToolPanel, UserMessage
from agentkit.agent import build_agent
from agentkit.testing import fake_model, tool_call
from agentkit.tools.calculator import calculator


def run(app, *texts):
    async def go():
        async with app.run_test() as pilot:
            for text in texts:
                await pilot.click("#prompt")
                await pilot.press(*text, "enter")
                await app.workers.wait_for_complete()
                await pilot.pause()
            return (
                [str(w.render()) for w in app.query(UserMessage)],
                [w.source for w in app.query(AssistantMessage)],
                [(p.title, str(p.result.render())) for p in app.query(ToolPanel)],
                str(app.query_one("#status").render()),
            )

    return asyncio.run(go())


def test_a_turn_shows_the_question_a_tool_panel_and_the_reply():
    model = fake_model(tool_call("calculator", {"expression": "6*7"}, "c1"), "It is **42**.")
    app = AgentApp(build_agent(model, [calculator], checkpointer=InMemorySaver()), "fake")
    users, replies, panels, status = run(app, "6*7?")
    assert users == ["> 6*7?"]
    assert panels == [('ok calculator {"expression": "6*7"}', "42")]
    assert replies == ["It is **42**."]
    assert status.startswith("fake")


def test_a_failed_tool_is_marked_and_the_app_keeps_going():
    model = fake_model(tool_call("calculator", {"expression": "1/0"}, "c1"), "Cannot.", "Hi.")
    app = AgentApp(build_agent(model, [calculator], checkpointer=InMemorySaver()), "fake")
    users, replies, panels, _ = run(app, "1/0?", "hello")
    assert panels[0][0].startswith("x calculator")
    assert replies == ["Cannot.", "Hi."] and len(users) == 2


def test_a_model_error_is_shown_and_the_input_comes_back():
    class Broken:
        async def astream(self, *args, **kwargs):
            raise ConnectionError("Ollama is not running")
            yield  # an async generator

    async def go():
        app = AgentApp(Broken(), "fake")
        async with app.run_test() as pilot:
            await pilot.click("#prompt")
            await pilot.press("h", "i", "enter")
            await app.workers.wait_for_complete()
            await pilot.pause()
            texts = [str(w.render()) for w in app.query(".error")]
            return texts, app.query_one("#prompt").disabled

    texts, disabled = asyncio.run(go())
    assert texts == ["Error: Ollama is not running"] and not disabled
