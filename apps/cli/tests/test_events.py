import asyncio

from langgraph.checkpoint.memory import InMemorySaver

from agent_cli.events import Done, Text, ToolCall, ToolResult, turn_events
from agentkit.agent import build_agent
from agentkit.testing import fake_model, tool_call
from agentkit.tools.calculator import calculator


def collect(agent, text, thread="t1"):
    async def go():
        return [event async for event in turn_events(agent, text, thread)]

    return asyncio.run(go())


def test_a_turn_gives_the_tool_call_its_result_the_text_and_the_end():
    model = fake_model(tool_call("calculator", {"expression": "6*7"}, "c1"), "It is 42.")
    events = collect(build_agent(model, [calculator]), "6*7?")
    assert events[0] == ToolCall("c1", "calculator", {"expression": "6*7"})
    assert events[1] == ToolResult("c1", "42", error=False)
    assert "".join(e.text for e in events if isinstance(e, Text)) == "It is 42."
    assert isinstance(events[-1], Done)


def test_a_tool_error_is_marked_as_an_error():
    model = fake_model(tool_call("calculator", {"expression": "1/0"}, "c1"), "Cannot.")
    events = collect(build_agent(model, [calculator]), "1/0?")
    (result,) = [e for e in events if isinstance(e, ToolResult)]
    assert result.error


def test_the_second_turn_remembers_the_first():
    model = fake_model("Hello, Ada.", "Your name is Ada.")
    agent = build_agent(model, [], checkpointer=InMemorySaver())
    collect(agent, "I am Ada.")
    collect(agent, "What is my name?")
    assert any("I am Ada." in str(m.content) for m in model.calls[1])


def test_a_paused_call_gives_an_approval_and_the_resume_shows_its_call_once(tmp_path):
    from langgraph.types import Command

    from agent_cli.events import Approval
    from agentkit.permissions import default_policy, permission_middleware
    from agentkit.tools.files import make_file_tools

    tools = make_file_tools(tmp_path)
    model = fake_model(tool_call("write_file", {"path": "a.txt", "content": "hi"}, "c1"), "Done.")
    middleware = permission_middleware(default_policy(), tools)
    agent = build_agent(model, tools, middleware=middleware, checkpointer=InMemorySaver())
    seen: set[str] = set()

    async def go(request):
        return [e async for e in turn_events(agent, request, "t1", seen)]

    first = asyncio.run(go("write a.txt"))
    assert isinstance(first[-2], Approval) and first[-2].requests[0]["name"] == "write_file"
    second = asyncio.run(go(Command(resume={"decisions": [{"type": "approve"}]})))
    calls = [e for e in first + second if isinstance(e, ToolCall)]
    assert len(calls) == 1  # the resume sent the paused AIMessage again; it is not shown twice
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "hi"
