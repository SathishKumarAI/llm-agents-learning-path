"""Lesson 03: streaming. Show text as the model writes it, and serve two users at once with async.

Owns: the demo for lesson 03.
Does not own: the reusable stream loop (agentkit.streaming).

Run:  uv run python lessons/03_streaming/main.py
"""

import asyncio
import sys
import time

from langchain_core.language_models import BaseChatModel

from agentkit import config
from agentkit.models import get_model
from agentkit.streaming import stream_reply

QUESTION = "Write 4 short lines about rivers."


def wait_for_all(model: BaseChatModel, question: str) -> tuple[str, float]:
    """Step 1: invoke. The user sees nothing until the whole reply is done."""
    start = time.perf_counter()
    reply = model.invoke(question)
    return str(reply.content), time.perf_counter() - start


async def collect(model: BaseChatModel, question: str) -> tuple[str, float]:
    """Read one async stream to the end. Return the text and the time to the first chunk."""
    start = time.perf_counter()
    first: float | None = None
    parts: list[str] = []
    async for chunk in model.astream(question):
        first = first if first is not None else time.perf_counter() - start
        parts.append(str(chunk.content))
    return "".join(parts), first or 0.0


async def two_users(model: BaseChatModel) -> tuple[float, list[float]]:
    """Step 3: two streams at the same time on one event loop, as a web server does."""
    start = time.perf_counter()
    results = await asyncio.gather(
        collect(model, "Name 3 rivers in India."), collect(model, "Name 3 rivers in Europe.")
    )
    return time.perf_counter() - start, [first for _, first in results]


def main(argv: list[str]) -> None:
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    model.invoke("Say ok.")  # warm-up: the first call in a process is slow, so do not time it

    print("--- Step 1: invoke, wait for all ---")
    text, total = wait_for_all(model, QUESTION)
    print(text)
    print(f"[the user waited {total:.2f} s before the first word]")

    print("--- Step 2: stream, print each chunk as it arrives ---")
    result = stream_reply(model, QUESTION, on_text=lambda t: print(t, end="", flush=True))
    print(f"\n[first token {result.first_token_s:.2f} s, done {result.total_s:.2f} s]")
    print("[tokens]", result.message.usage_metadata)

    print("--- Step 3: async, two users at the same time ---")
    total, firsts = asyncio.run(two_users(model))
    print(
        f"[both done in {total:.2f} s; first token for each user: {firsts[0]:.2f} s, "
        f"{firsts[1]:.2f} s]"
    )


if __name__ == "__main__":
    main(sys.argv)
