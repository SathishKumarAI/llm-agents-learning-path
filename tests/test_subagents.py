from langchain_core.messages import BaseMessage

from agentkit.agent import build_agent
from agentkit.subagents import make_subagent_tool
from agentkit.testing import fake_model, tool_call


def test_the_subagent_tool_returns_only_the_subagent_final_answer():
    worker = build_agent(fake_model("The bug is in shop/pricing.py line 3."), [])
    tool = make_subagent_tool("explorer", "Finds code.", worker)
    assert tool.invoke({"task": "Find the bug"}) == "The bug is in shop/pricing.py line 3."


def test_the_subagent_gets_only_the_task_not_the_supervisor_history():
    worker_model = fake_model("done")
    tool = make_subagent_tool("coder", "Edits code.", build_agent(worker_model, []))
    supervisor_model = fake_model(tool_call("coder", {"task": "Fix line 3"}), "All fixed.")
    supervisor = build_agent(supervisor_model, [tool])
    supervisor.invoke({"messages": [("user", "a long request with many details")]})

    assert [m.content for m in worker_model.calls[0]] == ["Fix line 3"]


def test_the_supervisor_sees_one_tool_result_not_the_subagent_steps():
    worker = build_agent(
        fake_model(tool_call("noop", {}), "found it"),
        [],
    )
    tool = make_subagent_tool("explorer", "Finds code.", worker)
    supervisor_model = fake_model(tool_call("explorer", {"task": "look"}), "ok")
    build_agent(supervisor_model, [tool]).invoke({"messages": [("user", "go")]})

    second_call = supervisor_model.calls[1]
    assert [m.type for m in second_call] == ["human", "ai", "tool"]
    assert second_call[-1].content == "found it"


def test_on_done_gets_every_message_of_the_subagent_run():
    seen: list[list[BaseMessage]] = []
    worker = build_agent(fake_model("result"), [])
    make_subagent_tool("x", "y", worker, on_done=seen.append).invoke({"task": "t"})
    assert [m.type for m in seen[0]] == ["human", "ai"]


def test_the_tool_has_the_given_name_and_description():
    tool = make_subagent_tool("reviewer", "Runs the tests.", build_agent(fake_model("ok"), []))
    assert (tool.name, tool.description) == ("reviewer", "Runs the tests.")
