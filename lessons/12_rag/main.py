"""Lesson 12: RAG. Search a handbook by meaning, answer from what was found, and cite the source.

Owns: the question key, the retrieval score, and the demo run for lesson 12.
Does not own: loading, splitting and the search tool (agentkit.rag).

Run:  uv run python lessons/12_rag/main.py [model]
"""

import sys
import time
from typing import Any

from langchain_core.vectorstores import InMemoryVectorStore

from agentkit import config
from agentkit.agent import build_agent
from agentkit.models import get_embeddings, get_model
from agentkit.rag import build_store, load_markdown, make_search_tool

SYSTEM = (
    "You answer customer questions for Brightwater Bikes. Always call search_handbook first. "
    "Answer only from the search results, in one or two sentences. End with the source in "
    "brackets, like [warranty.md]. If the results do not answer the question, say that the "
    "handbook does not cover it."
)

# question, the section that holds the answer, a fact the answer must contain
KEY = [
    ("How long is the warranty on an e-bike battery?", "warranty.md > E-bike batteries", "3 years"),
    (
        "How long until I get my money back after a return?",
        "returns.md > Refunds",
        "5 working days",
    ),
    ("Can I return a helmet I have worn?", "returns.md > Items that cannot be returned", "not"),
    ("How much does a full service cost?", "repairs.md > Prices", "119"),
    ("How many days does delivery to Cedar Falls take?", "shipping.md > Times", "4"),
    ("How should I store my e-bike battery over winter?", "ebike-battery.md > Storage", "40%"),
]
OUT_OF_SCOPE = "Do you sell skateboards?"


def place(store: InMemoryVectorStore, question: str, target: str, k: int = 3) -> int | None:
    """The rank (1 = top) of the target section in the search results, or None if not in top k."""
    hits = store.similarity_search(question, k=k)
    names = [f"{d.metadata['source']} > {d.metadata['section']}" for d in hits]
    return names.index(target) + 1 if target in names else None


def main(argv: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    start = time.perf_counter()
    chunks = load_markdown(config.HANDBOOK_PATH)
    store = build_store(chunks, get_embeddings())
    print(f"--- {len(chunks)} sections embedded in {time.perf_counter() - start:.1f} s ---")

    print("--- Step 1: retrieval only. Is the right section found? ---")
    ranks = [place(store, q, target) for q, target, _ in KEY]
    for (question, target, _), rank in zip(KEY, ranks, strict=True):
        print(f"  rank {rank}: {question}  ->  {target}")
    top1 = sum(r == 1 for r in ranks)
    top3 = sum(r is not None for r in ranks)
    print(f"  hit@1 {top1}/{len(KEY)}, hit@3 {top3}/{len(KEY)}")

    print("--- Step 2: the agent answers, with a citation ---")
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
    agent: Any = build_agent(model, [make_search_tool(store)], system_prompt=SYSTEM)
    right = 0
    for question, target, fact in KEY:
        answer = str(agent.invoke({"messages": [("user", question)]})["messages"][-1].content)
        ok = fact.lower() in answer.lower() and target.split(" > ")[0] in answer
        right += ok
        print(f"  {'OK  ' if ok else 'MISS'} {question}\n       {answer}")
    print(f"  answers with the fact and the source: {right}/{len(KEY)}")

    print("--- Step 3: a question the handbook does not answer ---")
    print("  ", agent.invoke({"messages": [("user", OUT_OF_SCOPE)]})["messages"][-1].content)


if __name__ == "__main__":
    main(sys.argv)
