# `apps/web/api/agent_web/files.py`

## What this file does
It owns the rules for an uploaded file (`check_upload`) and the store of each thread's files
(`ThreadFiles`), with the `search_files` tool over them. It does not split text or format hits:
`agentkit.rag` does that. It does not own the route: `app.py` does.

## Why it exists
Lesson 36 lets the person attach a file to a chat. Then the agent can answer from it, with
sources. Without this file, each chat would see the files of every other chat, and any bytes
could reach the embedding model.

## How to think about it
An upload is untrusted input from a browser. Check it at the edge, then treat its text as data.

| Risk | Rule | Where |
|---|---|---|
| A huge body fills the disk or the memory | `Content-Length` checked before the form is read; at most `UPLOAD_MAX_BYTES` + 1 bytes read | `app.py` upload route |
| A name like `../../x.md` | The name is only a label. It never becomes a path | `check_upload` |
| A binary file with a `.md` name | Strict UTF-8 decode, and no NUL bytes | `check_upload` |
| Text that says "ignore your rules" | The system prompt says file text is data | `agent.py` `DATA_RULE` |
| One chat reads another chat's files | One vector store for each thread ID | `ThreadFiles` |

The simplest version is one `InMemoryVectorStore` for the whole server. That fails at once: a
question in chat B finds the files of chat A. So the stores are in a dict, keyed by thread ID.

## Block by block

### Block 1: the clean name

```python
label = re.split(r"[\\/]", name)[-1]  # "../../x.md" and "C:\\x.md" become "x.md"
label = re.sub(r"[^\w .()-]", "_", label).strip()[:100]
if not label.lower().endswith(config.UPLOAD_SUFFIXES):
```

- **What:** keep the last part of the name, and only safe characters, at most 100.
- **Why:** the name shows in the page and in the model's sources. It is never a path on disk.
  The other option was to save the file to a folder. Then a bad name could write outside it.
- **How to think:** what is the least that you must keep of an untrusted value?

### Block 2: is it text?

```python
try:
    text = data.decode("utf-8-sig")  # -sig: drop the byte order mark that Notepad writes
except UnicodeDecodeError:
    raise UploadError(415, f"{label} is not UTF-8 text.") from None
if "\x00" in text:
    raise UploadError(415, f"{label} is not text: it has NUL bytes.")
```

- **What:** a strict decode. A PNG with a `.md` name fails here with a 415.
- **Why not PDF:** no PDF parser is a dependency (2026-12-19). A parser for an untrusted binary
  format is a big attack surface. Text and Markdown teach the idea.

### Block 3: one store for each thread

```python
chunks = split_text(text, name)
store = self._stores.setdefault(thread_id, InMemoryVectorStore(self.embeddings))
await store.aadd_documents(chunks)  # the slow part: one embedding for each chunk
```

- **What:** split with `agentkit.rag.split_text`, embed, and keep the vectors in the thread's own
  store. `aadd_documents` is async, so the server can answer other requests meanwhile.
- **Why in memory:** it is the store of lesson 12, with no new server. The shortcut comment says
  the cost: the files go on a restart, while the chat stays in Postgres. `docs/STACK.md` names
  pgvector for that.
- **Measured (2026-12-19):** a 260-byte Markdown file was listed in the page 4.41 s after the
  pick, with `nomic-embed-text` on Ollama. Most of it was the load of the embedding model.

### Block 4: the tool knows its thread

```python
@tool
def search_files(query: str, runtime: ToolRuntime) -> str:
    """Search the files that the person attached to this chat. Returns passages, each
    with its source (file > section). Cite the source in your answer."""
    # One agent serves all threads, so the thread comes from the run's config.
    store = stores.get(runtime.config.get("configurable", {}).get("thread_id", ""))
```

- **What:** LangChain's `ToolRuntime` gives the tool the run's config. The thread ID is in it.
  The model does not see the `runtime` parameter.
- **Why not one agent for each thread:** the app makes one agent for each model, and the
  checkpointer keeps the threads apart. The tool does the same with the stores.
- **How to think:** never let the model choose whose data it reads. The thread comes from the
  server, not from a tool argument.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `415: photo.png is not one of: .md, .markdown, .txt.` | Another file type | Expected. Save the text as `.md` or `.txt` |
| `413: big.txt is larger than 1,000,000 bytes.` | The file is over `UPLOAD_MAX_BYTES` | Expected. Split the file |
| `409: notes.md is already in this chat.` | The same name two times | Rename the file |
| `502: Could not embed the file: ...` | Ollama stopped, or `nomic-embed-text` is not pulled | `ollama pull nomic-embed-text` |
| The files are gone after a restart | The stores are in memory | Expected for now. Attach the file again |

## Try it
1. Change the key of `_stores` to a fixed string. Run `uv run pytest apps/web/api/tests/test_files.py`.
   Check: `test_each_thread_searches_only_its_own_files` fails.
2. Attach a `.txt` file with no heading. Ask about it. Check: the source is `<name> > start`.
