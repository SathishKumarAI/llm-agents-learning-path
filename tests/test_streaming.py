from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agentkit.streaming import stream_reply


def fake(text: str) -> GenericFakeChatModel:
    return GenericFakeChatModel(messages=iter([AIMessage(content=text)]))


def test_stream_reply_calls_on_text_for_each_chunk_in_order():
    seen: list[str] = []
    stream_reply(fake("one two three"), "x", on_text=seen.append)
    assert seen == ["one", " ", "two", " ", "three"]


def test_stream_reply_returns_the_full_message_built_from_the_chunks():
    result = stream_reply(fake("one two three"), "x", on_text=lambda _: None)
    assert result.message.content == "one two three"


def test_stream_reply_times_are_positive_and_first_token_is_not_after_the_end():
    result = stream_reply(fake("a b"), "x", on_text=lambda _: None)
    assert 0 <= result.first_token_s <= result.total_s
