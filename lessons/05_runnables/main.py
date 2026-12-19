"""Lesson 05: runnables. One interface (invoke, batch, stream) for prompts, models and parsers.

Owns: the demo for lesson 05.
Does not own: model creation (agentkit.models).

Run:  uv run python lessons/05_runnables/main.py
"""

import sys
import time
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda, RunnableParallel

from agentkit import config
from agentkit.models import get_model

FEELING = ChatPromptTemplate.from_template("One word for the feeling of: {text}")
INPUTS = [
    {"text": t} for t in ["winning a prize", "losing keys", "a sunny morning", "a long queue"]
]


def feeling_chain(model: BaseChatModel) -> Runnable:
    """prompt | model | parser. Each part is a Runnable, so the whole chain is one too."""
    return FEELING | model | StrOutputParser()


def count_words(inputs: dict) -> int:
    return len(inputs["text"].split())


def analyse(model: BaseChatModel) -> Runnable:
    """Two branches on the same input, at the same time. The result is a dict of both."""
    return RunnableParallel(
        feeling=feeling_chain(model),
        words=RunnableLambda(count_words),
    )


def with_backup(primary: Runnable, backup: Runnable) -> Runnable:
    """If primary raises, run backup with the same input."""
    return primary.with_fallbacks([backup])


def timed(fn: Any) -> tuple[Any, float]:
    start = time.perf_counter()
    result = fn()
    return result, time.perf_counter() - start


def main(argv: list[str]) -> None:
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    chain = feeling_chain(model)

    print("--- Step 1: a chain is a Runnable ---")
    print(chain.invoke(INPUTS[0]), "| input variables:", FEELING.input_variables)

    print("--- Step 2: batch against one by one (16 inputs, after a warm-up batch) ---")
    many = INPUTS * 4
    chain.batch(INPUTS, config={"max_concurrency": 4})  # warm-up: the first batch is slow
    out, seq = timed(lambda: [chain.invoke(x) for x in many])
    _, par = timed(lambda: chain.batch(many, config={"max_concurrency": 4}))
    print(out[:4], f"| one by one {seq:.2f} s, batch {par:.2f} s")

    print("--- Step 3: two branches in parallel ---")
    print(analyse(model).invoke(INPUTS[2]))

    print("--- Step 4: fallback from a missing model to a working one ---")
    safe = with_backup(get_model("ollama:no-such-model"), model)
    reply, seconds = timed(lambda: safe.invoke("Say hi in 2 words"))
    print(repr(reply.content), f"| {seconds:.2f} s")


if __name__ == "__main__":
    main(sys.argv)
