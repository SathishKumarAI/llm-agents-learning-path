import importlib.util
from pathlib import Path

from langchain_core.embeddings import Embeddings

from agentkit import config
from agentkit.rag import build_store, load_markdown

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson12_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

WORDS = ["warranty", "battery", "refund", "helmet", "service", "delivery", "store", "skateboard"]


class KeywordEmbedding(Embeddings):
    """A fake embedding: one number for each word in WORDS. Same text, same vector, no server."""

    def _vector(self, text: str) -> list[float]:
        text = text.lower()
        return [float(text.count(w)) + 0.01 for w in WORDS]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


def test_the_handbook_has_a_section_for_every_answer_in_the_key():
    sections = {
        f"{c.metadata['source']} > {c.metadata['section']}"
        for c in load_markdown(config.HANDBOOK_PATH)
    }
    assert {target for _, target, _ in lesson.KEY} <= sections


def test_each_key_fact_is_written_in_its_section():
    text = {
        f"{c.metadata['source']} > {c.metadata['section']}": c.page_content
        for c in load_markdown(config.HANDBOOK_PATH)
    }
    for _, target, fact in lesson.KEY:
        assert fact.lower() in text[target].lower(), target


def test_place_gives_the_rank_of_the_target_section():
    store = build_store(load_markdown(config.HANDBOOK_PATH), KeywordEmbedding())
    assert lesson.place(store, "battery warranty", "warranty.md > E-bike batteries") == 1


def test_place_gives_none_when_the_target_is_not_in_the_top_k():
    store = build_store(load_markdown(config.HANDBOOK_PATH), KeywordEmbedding())
    assert lesson.place(store, "battery warranty", "repairs.md > Workshop", k=1) is None
