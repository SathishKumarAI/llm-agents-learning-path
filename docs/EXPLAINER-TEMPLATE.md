# Explainer template

Each code or config file in this repo has an explainer beside it. The explainer has the same
name plus `.md`. Example: `src/agentkit/config.py` has `src/agentkit/config.py.md`.

`tests/test_explainers.py` fails if a file has no explainer. CI runs that test.

## Why each file has an explainer

| Reason | Effect |
|---|---|
| You learn by reading code with its reasons | The "why" is next to the "what" |
| Comments must stay short | The long reasoning goes in the explainer, not in the code |
| A new session must start from facts | Read one explainer, not the whole repo |

## Rules for the text

- Write in ASD-STE100 Simplified Technical English. Sentences have 20 words or fewer.
- Use the Karpathy method: start from the simplest version that works. Show why each line is there.
- Quote the code exactly. Do not paraphrase code.
- No em dash or en dash.
- If you change the file, change its explainer in the same commit.

## Sections (use this order)

```markdown
# `<path/to/file>`

## What this file does
One to three sentences. What the file owns. What it does not own.

## Why it exists
The problem it solves. What breaks if you delete it.

## How to think about it
The mental model. Start from first principles. Give the simplest version first,
then say what the real version adds and why.

## Block by block
### Block 1: <short name>
    <the exact code of the block>
- **What:** what the block does.
- **Why:** why it is there, and the other option that we did not use.
- **How to think:** the question to ask yourself when you write a block like this.

(One sub-section for each block.)

## What can go wrong
| Symptom | Cause | Fix |

## Try it
One to three exercises. Each exercise has a check that shows you did it correctly.
```
