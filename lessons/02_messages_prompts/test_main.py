import importlib.util
from pathlib import Path

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson02_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_prompt_puts_system_then_history_then_question_in_order():
    history = [HumanMessage("My name is Ada."), AIMessage("Hello, Ada.")]
    messages = lesson.PROMPT.invoke(
        {"role": "tutor", "max_words": 10, "history": history, "question": "What is my name?"}
    ).to_messages()

    assert [m.type for m in messages] == ["system", "human", "ai", "human"]
    assert messages[0].content == "You are a tutor. Answer in at most 10 words."
    assert messages[-1].content == "What is my name?"


def test_chat_returns_the_reply_and_a_history_two_messages_longer():
    model = FakeMessagesListChatModel(responses=[AIMessage("Hello, Ada.")])
    text, history = lesson.chat(model, [], "My name is Ada.")

    assert text == "Hello, Ada."
    assert [m.type for m in history] == ["human", "ai"]


def test_chat_does_not_change_the_history_list_it_was_given():
    model = FakeMessagesListChatModel(responses=[AIMessage("ok")])
    history: list = []
    lesson.chat(model, history, "hi")
    assert history == []


def test_few_shot_examples_are_question_answer_pairs():
    assert len(lesson.FEW_SHOT) % 2 == 0
    for question, answer in zip(lesson.FEW_SHOT[::2], lesson.FEW_SHOT[1::2], strict=True):
        assert question.type == "human"
        assert answer.type == "ai"


def test_commit_subject_strips_whitespace_from_the_reply():
    model = FakeMessagesListChatModel(responses=[AIMessage("  fix(api): reject empty body \n")])
    subject = lesson.commit_subject(model, "the api crashed on an empty body")
    assert subject == "fix(api): reject empty body"
