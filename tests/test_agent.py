from langchain.agents.middleware import wrap_tool_call
from langchain_core.tools import tool

from agentkit.agent import build_agent
from agentkit.testing import fake_model, tool_call


@tool
def echo(text: str) -> str:
    """Return the text."""
    return text


@tool
def boom(text: str) -> str:
    """Always fails."""
    raise KeyError("no such record")


def run(agent, question: str = "go") -> list:
    return agent.invoke({"messages": [("user", question)]})["messages"]


def test_build_agent_runs_a_tool_and_returns_the_answer():
    messages = run(build_agent(fake_model(tool_call("echo", {"text": "hi"}), "done"), [echo]))
    assert [m.type for m in messages] == ["human", "ai", "tool", "ai"]
    assert messages[2].content == "hi"
    assert messages[-1].content == "done"


def test_build_agent_returns_a_tool_error_to_the_model_instead_of_crashing():
    messages = run(build_agent(fake_model(tool_call("boom", {"text": "x"}), "sorry"), [boom]))
    assert messages[2].content == "Error: 'no such record'"
    assert messages[2].status == "error"
    assert messages[-1].content == "sorry"


def test_build_agent_stops_at_the_model_call_limit():
    looping = fake_model(*[tool_call("echo", {"text": "again"})] * 10)
    messages = run(build_agent(looping, [echo], max_model_calls=3))
    assert "Model call limits exceeded" in messages[-1].content
    assert len(looping.calls) == 3


def test_build_agent_puts_the_system_prompt_first():
    model = fake_model("ok")
    run(build_agent(model, [], system_prompt="Be brief."))
    assert model.calls[0][0].content == "Be brief."


def test_build_agent_runs_extra_middleware():
    seen: list[str] = []

    @wrap_tool_call
    def record(request, handler):
        seen.append(request.tool_call["name"])
        return handler(request)

    run(
        build_agent(
            fake_model(tool_call("echo", {"text": "a"}), "done"), [echo], middleware=[record]
        )
    )
    assert seen == ["echo"]
