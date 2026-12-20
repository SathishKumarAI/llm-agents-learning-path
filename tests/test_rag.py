from pathlib import Path

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from agentkit import config
from agentkit.models import get_embeddings
from agentkit.rag import build_store, load_markdown, make_search_tool, split_text


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    (tmp_path / "README.md").write_text("# Index\nNot a policy.\n", encoding="utf-8")
    (tmp_path / "returns.md").write_text(
        "# Returns\n\n## Window\n\nReturn within 30 days.\n\n## Refunds\n\nRefund in 5 days.\n",
        encoding="utf-8",
    )
    (tmp_path / "shipping.md").write_text(
        "# Shipping\n\n## Costs\n\nFree over 500.\n", encoding="utf-8"
    )
    return tmp_path


def test_load_markdown_makes_one_chunk_for_each_section_with_its_source(folder):
    chunks = load_markdown(folder)
    found = {(c.metadata["source"], c.metadata["section"], c.page_content) for c in chunks}
    assert found == {
        ("returns.md", "Window", "Return within 30 days."),
        ("returns.md", "Refunds", "Refund in 5 days."),
        ("shipping.md", "Costs", "Free over 500."),
    }


def test_load_markdown_skips_the_folder_readme(folder):
    assert all(c.metadata["source"] != "README.md" for c in load_markdown(folder))


def test_load_markdown_refuses_an_empty_folder(tmp_path):
    with pytest.raises(FileNotFoundError, match="no Markdown files"):
        load_markdown(tmp_path)


def test_search_tool_returns_numbered_results_with_their_source(folder):
    store = build_store(load_markdown(folder), DeterministicFakeEmbedding(size=16))
    out = make_search_tool(store, k=2).invoke({"query": "refund"})

    assert out.count("[") == 2
    assert out.startswith("[1] ")
    assert "(source: " in out


def test_search_tool_never_returns_more_than_k_results(folder):
    store = build_store(load_markdown(folder), DeterministicFakeEmbedding(size=16))
    assert make_search_tool(store, k=1).invoke({"query": "x"}).count("(source: ") == 1


def test_get_embeddings_sends_ollama_to_the_configured_url(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_BASE_URL", "http://ollama.test:1234")
    embeddings = get_embeddings("ollama:nomic-embed-text")
    assert embeddings.base_url == "http://ollama.test:1234"  # type: ignore[attr-defined]


def test_split_text_keeps_text_with_no_heading_and_cuts_a_long_section():
    plain = split_text("Bring 3 boxes.", "notes.txt")
    assert [(c.page_content, c.metadata["source"], c.metadata["section"]) for c in plain] == [
        ("Bring 3 boxes.", "notes.txt", "start")
    ]
    long = split_text("## One\n\n" + "word " * 1000, "long.md")
    assert len(long) > 1 and all(len(c.page_content) <= config.UPLOAD_CHUNK_CHARS for c in long)
    assert {c.metadata["section"] for c in long} == {"One"}
