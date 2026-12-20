"""Files that the person attaches to one thread, and the search_files tool over them.

Owns: check_upload() (the limits on an untrusted upload) and ThreadFiles (one store per thread).
Does not own: splitting and the hit format (agentkit.rag), the embedding model, or the route.
"""

import re

from langchain.tools import ToolRuntime
from langchain_core.embeddings import Embeddings
from langchain_core.tools import BaseTool, tool
from langchain_core.vectorstores import InMemoryVectorStore

from agentkit import config
from agentkit.rag import format_hits, split_text


class UploadError(ValueError):
    """A refused upload. status: the HTTP status for the route to send."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def check_upload(name: str, data: bytes) -> tuple[str, str]:
    """(a clean file name, the text), or UploadError. The name is only a label: it never
    becomes a path on disk, but it shows in the page and in the model's sources."""
    label = re.split(r"[\\/]", name)[-1]  # "../../x.md" and "C:\\x.md" become "x.md"
    label = re.sub(r"[^\w .()-]", "_", label).strip()[:100]
    if not label.lower().endswith(config.UPLOAD_SUFFIXES):
        allowed = ", ".join(config.UPLOAD_SUFFIXES)
        raise UploadError(415, f"{label or 'This file'} is not one of: {allowed}.")
    if len(data) > config.UPLOAD_MAX_BYTES:
        raise UploadError(413, f"{label} is larger than {config.UPLOAD_MAX_BYTES:,} bytes.")
    try:
        text = data.decode("utf-8-sig")  # -sig: drop the byte order mark that Notepad writes
    except UnicodeDecodeError:
        raise UploadError(415, f"{label} is not UTF-8 text.") from None
    if "\x00" in text:
        raise UploadError(415, f"{label} is not text: it has NUL bytes.")
    if not text.strip():
        raise UploadError(422, f"{label} is empty.")
    return label, text


class ThreadFiles:
    """One vector store for each thread, so a chat finds only its own files."""

    def __init__(self, embeddings: Embeddings) -> None:
        self.embeddings = embeddings
        # shortcut: in memory, lost on restart while the chat stays in Postgres. Use pgvector
        # (docs/STACK.md) when files must live as long as the chats.
        self._stores: dict[str, InMemoryVectorStore] = {}
        self._files: dict[str, list[dict[str, object]]] = {}

    def listed(self, thread_id: str) -> list[dict[str, object]]:
        return self._files.get(thread_id, [])

    async def add(self, thread_id: str, name: str, text: str) -> dict[str, object]:
        files = self._files.setdefault(thread_id, [])
        if any(f["name"] == name for f in files):
            raise UploadError(409, f"{name} is already in this chat.")
        if len(files) >= config.UPLOAD_MAX_FILES:
            raise UploadError(409, f"This chat has {config.UPLOAD_MAX_FILES} files already.")
        chunks = split_text(text, name)
        store = self._stores.setdefault(thread_id, InMemoryVectorStore(self.embeddings))
        await store.aadd_documents(chunks)  # the slow part: one embedding for each chunk
        row: dict[str, object] = {"name": name, "chunks": len(chunks), "chars": len(text)}
        files.append(row)
        return row

    def drop(self, thread_id: str) -> None:
        self._stores.pop(thread_id, None)
        self._files.pop(thread_id, None)

    def search_tool(self) -> BaseTool:
        stores = self._stores

        @tool
        def search_files(query: str, runtime: ToolRuntime) -> str:
            """Search the files that the person attached to this chat. Returns passages, each
            with its source (file > section). Cite the source in your answer."""
            # One agent serves all threads, so the thread comes from the run's config.
            store = stores.get(runtime.config.get("configurable", {}).get("thread_id", ""))
            if store is None:
                return "No files are attached to this chat. Ask the person to attach one."
            return format_hits(store.similarity_search(query, k=config.RAG_TOP_K))

        return search_files
