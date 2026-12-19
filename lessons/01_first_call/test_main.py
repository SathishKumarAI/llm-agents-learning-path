import importlib.util
import io
import json
from pathlib import Path

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson01_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_ask_returns_text_and_token_counts_from_the_model():
    usage = {"input_tokens": 12, "output_tokens": 5, "total_tokens": 17}
    model = GenericFakeChatModel(
        messages=iter([AIMessage(content="An LLM.", usage_metadata=usage)])
    )
    text, tokens = lesson.ask(model, "What is an LLM?")
    assert text == "An LLM."
    assert tokens["total_tokens"] == 17


def test_ask_raw_sends_ollama_chat_json_and_reads_the_message(monkeypatch):
    sent = {}

    def fake_urlopen(request, timeout):
        sent["url"] = request.full_url
        sent["body"] = json.loads(request.data)
        return io.BytesIO(json.dumps({"message": {"content": "Hello."}}).encode())

    monkeypatch.setattr(lesson.urllib.request, "urlopen", fake_urlopen)
    answer = lesson.ask_raw("Hi?", model="llama3.1:8b", base_url="http://ollama.test")

    assert answer == "Hello."
    assert sent["url"] == "http://ollama.test/api/chat"
    assert sent["body"]["messages"] == [{"role": "user", "content": "Hi?"}]
    assert sent["body"]["stream"] is False
