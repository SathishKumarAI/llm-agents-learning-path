# `lessons/12_rag/test_main.py`

## What this file does
It checks that the question key matches the handbook, and tests `place` with a fake embedding that
needs no model server.

## Why it exists
If someone edits the handbook, the key can go stale: a section is renamed, a number changes. Then
the lesson would score right answers as wrong. These tests catch that at once.

## How to think about it
A real embedding model is slow and needs a server. For a test of the **ranking code**, any
embedding that gives the same vector for the same text is enough.

## Block by block

### Block 1: a fake embedding

```python
class KeywordEmbedding(Embeddings):
    """A fake embedding: one number for each word in WORDS. Same text, same vector, no server."""

    def _vector(self, text: str) -> list[float]:
        text = text.lower()
        return [float(text.count(w)) + 0.01 for w in WORDS]
```

- **What:** each vector has 8 numbers: how often each key word appears.
- **Why `+ 0.01`:** a vector of only zeros has no direction, and cosine similarity divides by its
  length. The small number keeps the length above zero.
- **Why not `DeterministicFakeEmbedding`:** its vectors are random for each text, so "battery" is not
  near "battery warranty". A ranking test needs vectors where similar words are near.

### Block 2: the key matches the handbook

```python
for _, target, fact in lesson.KEY:
    assert fact.lower() in text[target].lower(), target
```

- **What:** each fact is written in its section. The `, target` part names the broken row.

## Try it

1. Change "119" in `data/handbook/repairs.md` to "129". Run `uv run pytest lessons/12_rag`.
   Check: the fact test fails and names `repairs.md > Prices`. Then change it back.
