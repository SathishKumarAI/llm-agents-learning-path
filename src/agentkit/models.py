"""Make a chat model (and an embedding model) from one "<provider>:<model>" string.

Owns: the one place where the repo creates a chat model or an embedding model.
Does not own: prompts, tools or agents (later lessons).
"""

from typing import Any

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from agentkit import config


def get_model(name: str | None = None, **kwargs: Any) -> BaseChatModel:
    """Return a chat model. `name` is like "anthropic:claude-sonnet-5-5"; default is LLM_MODEL."""
    name = name or config.LLM_MODEL
    if name.startswith("ollama:"):
        kwargs.setdefault("base_url", config.OLLAMA_BASE_URL)
    return init_chat_model(name, **kwargs)


def get_embeddings(name: str | None = None, **kwargs: Any) -> Embeddings:
    """Return an embedding model. `name` is like "ollama:nomic-embed-text"; default EMBED_MODEL."""
    name = name or config.EMBED_MODEL
    if name.startswith("ollama:"):
        kwargs.setdefault("base_url", config.OLLAMA_BASE_URL)
    return init_embeddings(name, **kwargs)
