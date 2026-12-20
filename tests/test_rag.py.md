# `tests/test_rag.py`

## What this file does
It tests the RAG module: one chunk for each section with its source, the README is skipped, an empty
folder is refused, the tool's output format and its limit `k`, and the Ollama URL for embeddings.

## Why it exists
The citation format (`(source: file > section)`) is what the model copies into its answers. If the
format breaks, every citation breaks.

## Block by block

### Block 1: one chunk for each section

```python
found = {(c.metadata["source"], c.metadata["section"], c.page_content) for c in chunks}
assert found == {
    ("returns.md", "Window", "Return within 30 days."),
    ("returns.md", "Refunds", "Refund in 5 days."),
    ("shipping.md", "Costs", "Free over 500."),
}
```

- **What:** a small folder with 2 files and 3 sections gives exactly 3 chunks, with the right text.
- **Why a set:** the order of files and chunks does not matter for the store. A set compares content.

### Block 2: the tool output

```python
store = build_store(load_markdown(folder), DeterministicFakeEmbedding(size=16))
out = make_search_tool(store, k=2).invoke({"query": "refund"})
```

- **Why `DeterministicFakeEmbedding` here:** this test checks the **format** and the **count**, not
  which chunk ranks first. Random vectors are fine for that.

### Block 3: one text, with no heading (lesson 36)

```python
plain = split_text("Bring 3 boxes.", "notes.txt")
```

- **What:** a `.txt` with no `##` is kept as one chunk with the section `start`. A long section is
  cut to chunks of `UPLOAD_CHUNK_CHARS` or fewer, and each keeps its section name.

## Try it

1. Change `k=1` to `k=10` in the limit test. Check: the count is 3 (there are only 3 chunks).
