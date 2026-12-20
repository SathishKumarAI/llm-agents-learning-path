# `src/agentkit/rag.py`

## What this file does
It reads a folder of Markdown files, makes one chunk for each `##` section (with the file and section
name), embeds the chunks into a vector store, and gives a `search_handbook` tool that returns the
closest chunks with their sources. For any one text (an upload, lesson 36) it gives
`split_text()`, and `format_hits()` formats hits for any search tool.

## Why it exists
Lesson 12 (the handbook), the CLI (search a project's docs) and the website (search uploaded files,
step 36) all need "find the relevant text and say where it came from".

## How to think about it
A chunk should answer one question. Too big, and the vector is a blur of many topics. Too small,
and the chunk has no context ("costs 49" with no word about what). A Markdown section is written by
a person to be about one thing, so it is a good chunk for free.

## Block by block

### Block 1: the splitter

```python
# One chunk for each "##" section: a section is one topic, so one chunk answers one question.
_SPLITTER = MarkdownHeaderTextSplitter([("#", "title"), ("##", "section")])
```

- **What:** LangChain's splitter cuts at headings and puts the heading text in `metadata`.
- **Why not a character splitter (every 500 characters):** it cuts in the middle of a sentence or a
  topic. The handbook sections are 40 to 70 words, so a heading split keeps each one whole.
- **Limit:** a section of 5,000 words would be one huge chunk. Then add a second split by size
  (`RecursiveCharacterTextSplitter`) after this one.

### Block 2: load

```python
files = sorted(p for p in folder.glob("*.md") if p.name != "README.md")
if not files:
    raise FileNotFoundError(f"no Markdown files in {folder.name}")
...
if "section" in chunk.metadata:  # text before the first "##" is a title only
    chunk.metadata["source"] = path.name
    chunks.append(chunk)
```

- **Why skip `README.md`:** it is an index of the files, not a policy. It would match many questions
  and push the real answer down.
- **Why skip text with no section:** the text under `# Title` and before the first `##` is empty in
  these files. An empty chunk wastes a search slot.
- **Why `source` is the file name only:** the citation must be short and must not show your disk
  layout.

### Block 3: store and search

```python
def build_store(chunks: list[Document], embeddings: Embeddings) -> InMemoryVectorStore:
    """Embed every chunk once. Search then compares the question's vector with these."""
    return InMemoryVectorStore.from_documents(chunks, embeddings)
```

- **Why `InMemoryVectorStore`:** it is in `langchain_core`, so no server and no new package (except
  `numpy`, which it needs: the first run failed with `NameError: name 'np' is not defined`).
  16 chunks fit in memory easily. The website uses Postgres with `pgvector`, so vectors persist.
- **Cost:** each chunk is embedded once at start. Measured: 18.7 s the first time (model load),
  2.8 s later.

### Block 4: the tool, and the hit format

```python
return "\n\n".join(
    f"[{n}] {d.page_content}\n(source: {d.metadata['source']} > {d.metadata['section']})"
    for n, d in enumerate(hits, start=1)
)
```

- **What:** numbered results, each with `(source: file > section)`.
- **Why the source in the tool result:** the model can only cite what it can see. With no source in
  the result, every citation would be a guess.
- **Why the docstring lists the topics:** the model decides from the docstring if this tool can
  help. "returns, warranty, shipping, battery care, repairs" tells it when to call it.
- **Why `format_hits` is its own function (lesson 36):** the web app's `search_files` gives the
  same `(source: file > section)` lines. The page reads them to show the sources on the card.

### Block 5: split one text (lesson 36)

```python
chunks = _CUTTER.split_documents(_SPLITTER.split_text(text))
for chunk in chunks:
    chunk.metadata["source"] = source
    chunk.metadata.setdefault("section", chunk.metadata.get("title", "start"))
```

- **What:** split on headings, then cut a long section to `UPLOAD_CHUNK_CHARS` with LangChain's
  `RecursiveCharacterTextSplitter`.
- **Why not `load_markdown`:** it drops the text before the first `##`. A `.txt` file has no `##`,
  so all of it would go. Here that text is kept, with the section `start` (or the `#` title).
- **Why a size cut:** a person's file can be one long section. One vector for 50 pages is a blur,
  and the embedding model has a context limit.

## Try it

1. Call `load_markdown(config.HANDBOOK_PATH)` and print `len(...)` and each `metadata`. Check: 16
   chunks, and no chunk from `README.md`.
