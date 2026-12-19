# `lessons/12_rag/main.py`

## What this file does
It embeds the handbook, scores retrieval alone (Step 1), lets an agent answer 6 questions with a
citation (Step 2), and asks one question the handbook cannot answer (Step 3).

## Why it exists
Most RAG demos show one good answer. This file shows the two numbers that tell you if a RAG system
works (retrieval and answers), and the failure that demos hide: an invented source.

## How to think about it
Debug RAG from the bottom up. First: is the right chunk found? (Step 1, no model needed.) Only then:
does the model use it well? (Step 2.) If you judge only the answers, you cannot tell a search bug
from a model bug.

## Block by block

### Block 1: the key

```python
# question, the section that holds the answer, a fact the answer must contain
KEY = [
    ("How long is the warranty on an e-bike battery?", "warranty.md > E-bike batteries", "3 years"),
    ...
]
```

- **What:** each question, where its answer lives, and a fact that a right answer must contain.
- **Why the section and not only the file:** `warranty.md` has 4 sections. A hit on the wrong
  section of the right file is still a miss.
- **Why paraphrases:** "How long until I get my money back?" shares almost no words with "Refunds".
  It tests search by meaning, not by keyword.

### Block 2: the rank

```python
def place(store: InMemoryVectorStore, question: str, target: str, k: int = 3) -> int | None:
    """The rank (1 = top) of the target section in the search results, or None if not in top k."""
    hits = store.similarity_search(question, k=k)
    names = [f"{d.metadata['source']} > {d.metadata['section']}" for d in hits]
    return names.index(target) + 1 if target in names else None
```

- **What:** where the right section is in the results.
- **Why a rank and not yes/no:** rank 2 is fine with `k=3` and fatal with `k=1`. The rank tells you
  how much room you have.

### Block 3: the answer check

```python
ok = fact.lower() in answer.lower() and target.split(" > ")[0] in answer
```

- **What:** the fact must be in the answer **and** the source file must be named.
- **Why both:** an answer with the right fact and no source cannot be checked by a customer. In the
  real run, `llama3.1:8b` gave 2 such answers.

### Block 4: out of scope

```python
OUT_OF_SCOPE = "Do you sell skateboards?"
```

- **Why:** a RAG agent always gets some search results, even when none are relevant. The test is
  what it does then. Both models cited a source that did not support the answer.

## Try it

1. Print `store.similarity_search_with_score(OUT_OF_SCOPE, k=3)`. Check: the top score is about 0.48,
   against about 0.87 for the battery warranty question (measured). A low top score is a sign that
   nothing relevant was found.
