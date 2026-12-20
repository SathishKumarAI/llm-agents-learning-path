# `apps/web/api/tests/test_files.py`

## What this file does
It tests the file upload of lesson 36 through the real API: the list, `search_files` with
sources, one store for each thread, the delete, each refusal, and an embedding model that is down.

## Why it exists
An upload is untrusted input. Each rule (type, size, text, name, count) needs a test that fails
if the rule goes. The embeddings are fake, so the tests need no Ollama.

## How to think about it
LangChain's `DeterministicFakeEmbedding` gives each text a fixed vector from a hash. The vectors
mean nothing, but a store with one file always returns that file's chunks. That is enough to test
the wiring and the sources. The quality of the search is lesson 12's subject, not this one.

## Block by block

### Block 1: upload, then ask

```python
r = upload(c, "t1", "notes.md", NOTES)
assert r.status_code == 201
assert r.json() == {"name": "notes.md", "chunks": 2, "chars": len(NOTES)}
```

- **What:** two `##` sections become two chunks. Then a scripted `search_files` call returns
  `(source: notes.md > Packing)`.
- **Why `TestClient(..., files=...)`:** it sends a real multipart body, with `Content-Length`, as
  a browser does.

### Block 2: the rules

```python
("photo.png", b"\x89PNG\r\n", 415),  # not on the type list
("fake.md", b"\xff\xfe\x00\x00 binary", 415),  # the name says text; the bytes do not
```

- **What:** one row for each refusal, with its status code. After each one, the file list is
  still empty.
- **How to think:** a rule with no failing test is a rule that a refactor can remove.

### Block 3: a name is only a label

```python
assert check_upload("../../etc/notes.md", b"hi")[0] == "notes.md"
```

- **What:** a path in the name is cut to its last part. Nothing is written to disk anyway.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `RuntimeError: Form data requires "python-multipart"` | The package is missing | `uv sync`. It is in `pyproject.toml` |

## Try it
1. Change `UPLOAD_SUFFIXES` to add `".png"`. Check: the `photo.png` row now fails at the UTF-8
   check with a 415, not at the type list. Put it back.
