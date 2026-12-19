from langchain_core.messages import HumanMessage

from agentkit.testing import fake_model, tool_call


def test_fake_model_accepts_bind_tools_and_returns_itself():
    model = fake_model("hi")
    assert model.bind_tools([]) is model


def test_fake_model_gives_replies_in_order_and_records_each_input():
    model = fake_model(tool_call("add", {"a": 1, "b": 2}), "3")
    first = model.invoke([HumanMessage("1 + 2?")])
    second = model.invoke([HumanMessage("again")])

    assert first.tool_calls[0]["name"] == "add"
    assert second.content == "3"
    assert [m[0].content for m in model.calls] == ["1 + 2?", "again"]


def test_each_fake_model_has_its_own_call_list():
    a, b = fake_model("x"), fake_model("y")
    a.invoke("q")
    assert b.calls == []
