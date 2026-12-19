# `src/agentkit/models.py`

## What this file does
`get_model()` turns a string like `"anthropic:claude-sonnet-5-5"` into a LangChain chat model.

## Why it exists
Each lesson and each app needs a model. If each one calls `init_chat_model` with its own
options, a change (like the Ollama address) must be made in many places. One function, one place.

## How to think about it
The string has two parts: `provider:model`. LangChain's `init_chat_model` reads the provider,
imports the right class (`ChatOllama`, `ChatAnthropic`, `ChatOpenAI`), and passes the model name.
Our function only adds the repo's defaults. It is 4 lines, on purpose. Do not wrap a library
function unless you add something.

## Block by block

### Block 1: the function

```python
def get_model(name: str | None = None, **kwargs: Any) -> BaseChatModel:
    name = name or config.LLM_MODEL
    if name.startswith("ollama:"):
        kwargs.setdefault("base_url", config.OLLAMA_BASE_URL)
    return init_chat_model(name, **kwargs)
```

- **What:** uses `LLM_MODEL` if no name is given. For Ollama, it adds the base URL.
- **Why `setdefault`:** a caller can still pass `base_url=...` and win. The default never hides a
  choice that the caller made.
- **Why `**kwargs`:** later lessons pass `temperature=0` or `max_tokens=...`. They go straight to
  the model class.
- **Why `config.LLM_MODEL` is read inside the function:** if it were a default argument
  (`name=config.LLM_MODEL`), Python would read it once at import time. Then a test that changes
  the setting would not see the change.
- **How to think:** when you wrap a library, ask: "What does my wrapper add?" Here: the repo
  default and the Ollama URL. Nothing else.

### Block 2: embeddings

```python
def get_embeddings(name: str | None = None, **kwargs: Any) -> Embeddings:
    """Return an embedding model. `name` is like "ollama:nomic-embed-text"; default EMBED_MODEL."""
    name = name or config.EMBED_MODEL
    if name.startswith("ollama:"):
        kwargs.setdefault("base_url", config.OLLAMA_BASE_URL)
    return init_embeddings(name, **kwargs)
```

- **What:** the same idea as `get_model`, for embedding models (lesson 12). `init_embeddings` reads
  the same `provider:model` format.
- **Why a different setting (`EMBED_MODEL`):** the chat model and the embedding model are different
  models. A paid chat model can use a free local embedding model.
- **Rule:** every chunk and every question must use the **same** embedding model. Vectors from two
  models do not compare.

## What can go wrong

| Error | Cause | Fix |
|---|---|---|
| `ValueError: Unable to infer model provider` | Wrong provider before `:` | Use a provider name from the error message |
| `TypeError: Anthropic authentication failed` | No key | Set `ANTHROPIC_API_KEY` in `.env` |
| `openai.OpenAIError: Missing credentials` | No key | Set `OPENAI_API_KEY` in `.env` |

Providers fail at different times. Measured on 2026-12-19 with no keys set:

| Provider | Fails when |
|---|---|
| Ollama | at the first `invoke` (server not running, or model not pulled) |
| Anthropic | at the first `invoke` |
| OpenAI | at once, when `get_model` creates the model |

So do not assume that a model object which was created can be used. Only a call proves it.

## Try it

1. With no keys set, run
   `uv run python -c "from agentkit.models import get_model; get_model('anthropic:claude-sonnet-5-5'); get_model('openai:gpt-5-mini')"`.
   Check: the Anthropic line passes and the OpenAI line raises `OpenAIError`.
