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
