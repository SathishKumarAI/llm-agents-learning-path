from langchain_ollama import ChatOllama

from agentkit import config
from agentkit.models import get_model


def test_get_model_uses_llm_model_setting_when_no_name_is_given(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "ollama:tiny-test-model")
    model = get_model()
    assert isinstance(model, ChatOllama)
    assert model.model == "tiny-test-model"


def test_get_model_sends_ollama_to_the_configured_base_url(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_BASE_URL", "http://ollama.test:1234")
    model = get_model("ollama:tiny-test-model")
    assert isinstance(model, ChatOllama)
    assert model.base_url == "http://ollama.test:1234"


def test_get_model_explicit_name_wins_over_setting(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODEL", "ollama:from-setting")
    model = get_model("ollama:from-argument")
    assert isinstance(model, ChatOllama)
    assert model.model == "from-argument"
