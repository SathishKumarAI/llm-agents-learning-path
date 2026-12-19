# Lesson 12: RAG (retrieval-augmented generation)

## Goal

At the end of this lesson, you can:

1. Split documents into chunks that each answer one question, and keep the source of each.
2. Turn text into vectors (embeddings) and search by meaning, not by exact words.
3. Measure retrieval by itself (hit@1, hit@3), before you judge the answers.
4. Give an agent a search tool, and check that it cites a source that it really used.

## Concept

A model does not know your documents. RAG gives it the right part of them at the right time:

```mermaid
flowchart LR
  subgraph once["Once, when the app starts"]
    D[handbook/*.md] --> S["split: one chunk for each ## section"] --> E1[embed each chunk] --> V[(vector store)]
  end
  subgraph each["Each question"]
    Q[question] --> E2[embed the question] --> N["nearest 3 chunks"] --> A((agent)) --> R["answer + [source]"]
  end
  V --> N
```

**An embedding** is a list of numbers (here 768) that stands for the meaning of a text. Texts with
a similar meaning have vectors that point in a similar direction. "How long until I get my money
back?" finds the "Refunds" section, though the two have almost no words in common.

**Why measure retrieval first.** If the right chunk is not found, no model can give the right answer
from it. So RAG has two scores, and you need both:

| Score | Question it answers | Here |
|---|---|---|
| hit@k (retrieval) | Is the right section in the top k results? | hit@1 5/6, hit@3 6/6 |
| Answer score | Is the fact in the answer, with the right source? | 4/6 or 6/6, by model |

## Code walk

| File | What it does |
|---|---|
| `data/handbook/*.md` | 5 made-up policy files (returns, warranty, shipping, battery, repairs) |
| `src/agentkit/rag.py` | `load_markdown` (one chunk for each section), `build_store`, `make_search_tool` |
| `src/agentkit/models.py` | `get_embeddings()`: the embedding model, from `EMBED_MODEL` |
| `main.py` | The key, Step 1 retrieval score, Step 2 answers, Step 3 an out-of-scope question |
| `test_main.py`, `tests/test_rag.py` | The key matches the handbook; ranks with a fake keyword embedding |

## Run it

```bash
ollama pull nomic-embed-text
uv run python lessons/12_rag/main.py ollama:qwen38-27b
```

Real runs on 2026-12-19, `nomic-embed-text` for embeddings, `temperature=0`:

**Step 1, retrieval (the same for both models, because it uses only the embeddings):**

```text
  rank 1: How long is the warranty on an e-bike battery?  ->  warranty.md > E-bike batteries
  rank 2: How long until I get my money back after a return?  ->  returns.md > Refunds
  rank 1: Can I return a helmet I have worn?  ->  returns.md > Items that cannot be returned
  rank 1: How much does a full service cost?  ->  repairs.md > Prices
  rank 1: How many days does delivery to Cedar Falls take?  ->  shipping.md > Times
  rank 1: How should I store my e-bike battery over winter?  ->  ebike-battery.md > Storage
  hit@1 5/6, hit@3 6/6
```

The money-back question found "Refunds" at rank 2, not 1. With `RAG_TOP_K = 3`, the agent still
gets it. With `k=1`, that question could not be answered. This is the reason k is more than 1.

**Steps 2 and 3, the answers:**

| | `llama3.1:8b` (1 min 4 s) | `qwen38-27b` (2 min 46 s) |
|---|---|---|
| Fact and source in the answer | 4/6 | **6/6** |
| The two misses | right facts, but no `[source]` | none |
| "Do you sell skateboards?" | "We do not sell skateboards ... [products.md]" | "The handbook does not cover whether we sell skateboards. [returns.md]" |

Look at Step 3 closely. Neither answer is fully right:

- `llama3.1:8b` stated a fact that the handbook does not contain, and cited **`products.md`, a file
  that does not exist**.
- `qwen38-27b` said the right thing, but cited `returns.md`, which says nothing about skateboards.

**A citation is also a claim.** To trust it, check that the cited file was in the search results,
and that it supports the sentence. Lesson 28 (evals) adds that check.

**A signal that nothing fits.** The search score of the best chunk (cosine similarity, measured):

| Question | Top result | Score |
|---|---|---|
| How long is the warranty on an e-bike battery? | `warranty.md > E-bike batteries` | 0.868 |
| Do you sell skateboards? | `shipping.md > Costs` | 0.477 |

A low top score means the handbook probably has no answer. An app can say so before it asks the
model at all.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `NameError: name 'np' is not defined` inside `langchain_core` | `InMemoryVectorStore` needs `numpy` | `uv add numpy` (done in this lesson) |
| `ResponseError: model 'nomic-embed-text' not found (status code: 404)` | The embedding model is not pulled | `ollama pull nomic-embed-text` |
| The right section is never found | Chunks too big (many topics) or too small (no context) | One topic for each chunk; measure hit@k |
| A source that does not exist | The model wrote it, not the tool | Check citations against the search results |
| The first build is slow | The embedding model loads into memory | Measured: 18.7 s the first time, 2.8 s later |

## Exercises

1. Set `RAG_TOP_K = 1` in `config.py`. Run Step 1 with `k=1`. Check: hit@1 is 5/6, so one question
   loses its answer.
2. Add a section "## Opening hours on holidays" to `repairs.md` with a new fact, and a row to `KEY`.
   Check: `uv run pytest lessons/12_rag` passes, then run the lesson.
3. Write a check for Step 3: the cited file name must be one of the sources that `search_handbook`
   returned. Check: `llama3.1:8b` fails it (`products.md` does not exist). `qwen38-27b` passes it:
   `returns.md` **was** in the results (rank 3, measured), though it says nothing about skateboards.
   So "the source was retrieved" is needed for a valid citation, but it is not enough.

Next: lesson 13, LangGraph: your own graph with nodes, edges and a plan.
