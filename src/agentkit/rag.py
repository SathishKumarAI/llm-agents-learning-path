"""RAG: split Markdown into sections, embed them, and give the agent a search tool with sources.

Owns: loading and splitting Markdown, the vector store, the hit format, and search_handbook.
Does not own: the embedding model (agentkit.models) or the web app's chat stores (lesson 36).
"""

from pathlib import Path

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.tools import BaseTool, tool
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from agentkit import config

# One chunk for each "##" section: a section is one topic, so one chunk answers one question.
_SPLITTER = MarkdownHeaderTextSplitter([("#", "title"), ("##", "section")])
# A file from a person can have one long section, or no heading at all (a .txt file).
_CUTTER = RecursiveCharacterTextSplitter(chunk_size=config.UPLOAD_CHUNK_CHARS, chunk_overlap=0)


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


def split_text(text: str, source: str) -> list[Document]:
    """Any Markdown or plain text (lesson 36): one chunk for each section, a long section cut to
    size. Unlike load_markdown, the text before the first "##" is kept: a .txt has no "##"."""
    chunks = _CUTTER.split_documents(_SPLITTER.split_text(text))
    for chunk in chunks:
        chunk.metadata["source"] = source
        chunk.metadata.setdefault("section", chunk.metadata.get("title", "start"))
    return chunks


def format_hits(hits: list[Document]) -> str:
    """Numbered passages, each with its source, so the model can cite them."""
    return "\n\n".join(
        f"[{n}] {d.page_content}\n(source: {d.metadata['source']} > {d.metadata['section']})"
        for n, d in enumerate(hits, start=1)
    )


def build_store(chunks: list[Document], embeddings: Embeddings) -> InMemoryVectorStore:
    """Embed every chunk once. Search then compares the question's vector with these."""
    return InMemoryVectorStore.from_documents(chunks, embeddings)


def make_search_tool(store: InMemoryVectorStore, k: int = config.RAG_TOP_K) -> BaseTool:
    @tool
    def search_handbook(query: str) -> str:
        """Search the shop handbook (returns, warranty, shipping, battery care, repairs)."""
        return format_hits(store.similarity_search(query, k=k))

    return search_handbook
