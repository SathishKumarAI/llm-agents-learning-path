"""Stream a model reply token by token, and measure how fast it starts and ends.

Owns: the sync streaming loop that the CLI uses to print text as it arrives.
Does not own: agent event streams (lesson 07) or the website stream (AG-UI, step 34).
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk


@dataclass
class StreamResult:
    message: AIMessageChunk  # all chunks added together: full text, token counts, tool calls
    first_token_s: float  # time to first token: what the user feels as "speed"
    total_s: float


def stream_reply(
    model: BaseChatModel, messages: Any, on_text: Callable[[str], None]
) -> StreamResult:
    """Call on_text for each text chunk as it arrives. Return the full message and the timings."""
    start = time.perf_counter()
    first: float | None = None
    full: AIMessageChunk | None = None
    for chunk in model.stream(messages):
        if first is None:
            first = time.perf_counter() - start
        full = chunk if full is None else full + chunk
        if isinstance(chunk.content, str) and chunk.content:
            on_text(chunk.content)
    total = time.perf_counter() - start
    return StreamResult(full or AIMessageChunk(content=""), first or total, total)
