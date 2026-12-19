import asyncio
import importlib.util
from pathlib import Path

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson03_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def fake(*texts: str) -> GenericFakeChatModel:
    return GenericFakeChatModel(messages=iter([AIMessage(content=t) for t in texts]))


def test_wait_for_all_returns_the_whole_text():
    text, seconds = lesson.wait_for_all(fake("all at once"), "q")
    assert text == "all at once"
    assert seconds >= 0


def test_collect_joins_async_chunks_into_the_full_text():
    text, first = asyncio.run(lesson.collect(fake("one two three"), "q"))
    assert text == "one two three"
    assert first >= 0


def test_two_users_runs_both_streams_and_reports_two_first_token_times():
    total, firsts = asyncio.run(lesson.two_users(fake("Ganga Yamuna Kaveri", "Rhine Danube Po")))
    assert len(firsts) == 2
    assert total >= max(firsts)
