import importlib.util
from pathlib import Path

from langchain_core.messages import AIMessage

from agentkit.agent import build_agent
from agentkit.memory import open_checkpointer
from agentkit.testing import fake_model

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson10_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def reply(text: str, input_tokens: int) -> AIMessage:
    usage = {"input_tokens": input_tokens, "output_tokens": 1, "total_tokens": input_tokens + 1}
    return AIMessage(content=text, usage_metadata=usage)


def test_ask_returns_the_reply_and_its_input_tokens(tmp_path):
    agent = build_agent(
        fake_model(reply("Hi Ada.", 38)), [], checkpointer=open_checkpointer(tmp_path / "m.sqlite")
    )
    assert lesson.ask(agent, "t", "I am Ada.") == ("Hi Ada.", 38)


def test_ask_reports_zero_tokens_when_the_model_sends_no_counts(tmp_path):
    agent = build_agent(
        fake_model("Hi."), [], checkpointer=open_checkpointer(tmp_path / "m.sqlite")
    )
    assert lesson.ask(agent, "t", "hi")[1] == 0


def test_long_chat_sends_every_turn_and_returns_one_count_for_each(tmp_path):
    model = fake_model(*[reply("ok", n) for n in range(len(lesson.TURNS))])
    agent = build_agent(model, [], checkpointer=open_checkpointer(tmp_path / "m.sqlite"))
    _, tokens = lesson.long_chat(agent, "t")

    assert tokens == list(range(len(lesson.TURNS)))
    # The last call saw the whole history: 7 questions and 6 earlier answers.
    assert len(model.calls[-1]) == 2 * len(lesson.TURNS) - 1
