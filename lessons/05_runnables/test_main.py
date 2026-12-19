import importlib.util
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson05_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def fake(*replies: str) -> FakeMessagesListChatModel:
    return FakeMessagesListChatModel(responses=[AIMessage(r) for r in replies])


def broken(_):
    raise ConnectionError("model server is down")


def test_feeling_chain_returns_a_plain_string_not_a_message():
    assert lesson.feeling_chain(fake("Elated")).invoke({"text": "winning a prize"}) == "Elated"


def test_feeling_chain_needs_the_text_variable():
    with pytest.raises(KeyError):
        lesson.feeling_chain(fake("x")).invoke({"wrong": "y"})


def test_batch_keeps_the_input_order():
    chain = lesson.feeling_chain(fake("A", "B", "C"))
    # max_concurrency=1 so the fake's replies come back in a known order.
    out = chain.batch([{"text": "1"}, {"text": "2"}, {"text": "3"}], config={"max_concurrency": 1})
    assert out == ["A", "B", "C"]


def test_analyse_runs_both_branches_on_the_same_input():
    result = lesson.analyse(fake("Serene")).invoke({"text": "a sunny morning"})
    assert result == {"feeling": "Serene", "words": 3}


def test_with_backup_uses_the_backup_when_the_primary_raises():
    chain = lesson.with_backup(RunnableLambda(broken), fake("Hello there"))
    assert chain.invoke("hi").content == "Hello there"


def test_with_backup_raises_when_both_fail():
    chain = lesson.with_backup(RunnableLambda(broken), RunnableLambda(broken))
    with pytest.raises(ConnectionError):
        chain.invoke("hi")
