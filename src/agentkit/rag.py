"""RAG: split Markdown into sections, embed them, and give the agent a search tool with sources.

Owns: loading and splitting Markdown, the vector store, and the search_handbook tool.
Does not own: the embedding model (agentkit.models) or the website's pgvector store (step 34).
"""

from pathlib import Path

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.tools import BaseTool, tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter

from agentkit import config

# One chunk for each "##" section: a section is one topic, so one chunk answers one question.
_SPLITTER = MarkdownHeaderTextSplitter([("#", "title"), ("##", "section")])


def load_markdown(folder: Path) -> list[Document]:
    """Each "##" section of each .md file becomes one Document, with its file and section."""
    files = sorted(p for p in folder.glob("*.md") if p.name != "README.md")
    if not files:
        raise FileNotFoundError(f"no Markdown files in {folder.name}")
    chunks: list[Document] = []
    for path in files:
        for chunk in _SPLITTER.split_text(path.read_text(encoding="utf-8")):
            if "section" in chunk.metadata:  # text before the first "##" is a title only
                chunk.metadata["source"] = path.name
                chunks.append(chunk)
    return chunks


def build_store(chunks: list[Document], embeddings: Embeddings) -> InMemoryVectorStore:
    """Embed every chunk once. Search then compares the question's vector with these."""
    return InMemoryVectorStore.from_documents(chunks, embeddings)


def make_search_tool(store: InMemoryVectorStore, k: int = config.RAG_TOP_K) -> BaseTool:
    @tool
    def search_handbook(query: str) -> str:
        """Search the shop handbook (returns, warranty, shipping, battery care, repairs)."""
        hits = store.similarity_search(query, k=k)
        return "\n\n".join(
            f"[{n}] {d.page_content}\n(source: {d.metadata['source']} > {d.metadata['section']})"
            for n, d in enumerate(hits, start=1)
        )

    return search_handbook
