"""Lesson 01: what one LLM call is, first as raw HTTP, then through LangChain.

Owns: the demo for lesson 01.
Does not own: model creation (agentkit.models) or settings (agentkit.config).

Run:  uv run python lessons/01_first_call/main.py
      uv run python lessons/01_first_call/main.py anthropic:claude-sonnet-5-5
"""

import json
import sys
import urllib.request

from langchain_core.language_models import BaseChatModel

from agentkit import config
from agentkit.models import get_model

QUESTION = "In one sentence: what is a large language model?"


def ask_raw(question: str, model: str, base_url: str = config.OLLAMA_BASE_URL) -> str:
    """Step 1: call Ollama with plain HTTP and JSON. No library. This is all an LLM call is."""
    body = {
        "model": model,
        "messages": [{"role": "user", "content": question}],
        "stream": False,
    }
    request = urllib.request.Request(
        f"{base_url}/api/chat",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())["message"]["content"]


def ask(model: BaseChatModel, question: str) -> tuple[str, dict]:
    """Step 2: the same call through LangChain. Same code for every provider."""
    reply = model.invoke(question)
    return str(reply.content), dict(reply.usage_metadata or {})


def main(argv: list[str]) -> None:
    name = argv[1] if len(argv) > 1 else config.LLM_MODEL

    if name.startswith("ollama:"):
        print("--- Step 1: raw HTTP ---")
        print(ask_raw(QUESTION, model=name.removeprefix("ollama:")))

    print(f"--- Step 2: LangChain, model = {name} ---")
    text, usage = ask(get_model(name), QUESTION)
    print(text)
    print("tokens:", usage)


if __name__ == "__main__":
    main(sys.argv)
