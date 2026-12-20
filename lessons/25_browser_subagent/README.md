# Lesson 25: a browser subagent

## Goal

At the end of this lesson, you can:

1. Wrap a browser agent as a subagent that returns a short report with sources.
2. Measure what the lead agent saves (its context) and what it costs (total tokens, time).
3. Compare the result with Browser Use, an open-source browser agent library.
4. Write a judge that checks the **parts** of a fact, not one exact phrase.

## Concept

Browser work fills a context fast: every action returns a snapshot. Lesson 14 showed that a
subagent is not worth it for small tasks. Browsing is the case it was made for: the researcher reads
the pages in its own context, and the lead agent gets 5 bullets and the sources.

```mermaid
sequenceDiagram
  participant L as lead agent
  participant R as browser_researcher (own context)
  participant B as browser
  L->>R: "list every e-bike with its price, and the status of orders 7, 13, 15"
  R->>B: open, read, type, submit ... (each step returns a snapshot)
  B-->>R: snapshots (about 2,000 tokens each, in R's context only)
  R-->>L: "- Volt Commuter 2380 ... - Order 15: Being packed. Sources: ..."
```

## Code walk

| File | What it does |
|---|---|
| `src/agentkit/researcher.py` | `make_browser_researcher(model, browser)`: the subagent tool and its rules |
| `main.py` | The task two ways: one agent with the browser, a lead with the researcher |
| `compare_browser_use.py` | The same task with Browser Use (run with `uv run --with browser-use==1.0.12`) |
| `test_main.py`, `tests/test_researcher.py` | The judge, the token count, what the lead sees |

## Run it

```bash
uv run python lessons/25_browser_subagent/main.py ollama:qwen38-27b
uv run --with browser-use==1.0.12 python lessons/25_browser_subagent/compare_browser_use.py
```

Real runs on 2026-12-19, `qwen38-27b`, task: two e-bike prices and three order statuses (5 facts):

| Way | Facts | Time | Largest call (context) | Total input tokens |
|---|---|---|---|---|
| one agent with the browser | 5/5 | 21.4 s | 2,236 | **9,187** |
| lead + researcher | 5/5 | 28.2 s | **703** (lead) | 11,971 (1,105 + 10,866) |
| Browser Use 1.0.12, local Chromium | 5/5 | 42.3 s (6 steps) | not measured | not measured |

1. **The lead's context stays small.** Its largest call was 703 tokens, against 2,236 for one agent.
   On a task 10 times longer, the one agent's context would reach the model's limit; the lead's
   would not.
2. **It costs more in total** (30% more tokens, 32% more time), as lesson 14 found. Use a subagent
   when the context, not the bill, is the problem.
3. **Browser Use also got 5/5**, but it took twice as long. Its default is a **cloud** browser: it
   asked for a Browser Use API key and would load pages on their servers. `Browser("chromium")` runs
   it locally.

### Two judge bugs, found by reading the answers

| The answer said | The judge looked for | Fix |
|---|---|---|
| `3,150` | `3150` | Remove thousands commas before the check |
| `Shipped (2026-05-20)`: the lead reworded the researcher's `Shipped on 2026-05-20` | `Shipped on 2026-05-20` | A fact is a set of parts: `("shipped", "2026-05-20")` |

The second one is also a lesson about subagents: **each handoff can reword a fact.** Here it was
harmless. A lead that summarizes a summary can also change a number or drop a "not". Ask the lead to
quote the researcher's facts, and check the final answer against the source, not against the report.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `MissingAPIKeyError: Browser() (a Browser Use Cloud browser) needs a Browser Use API key` | Browser Use's default cloud browser | `Agent(..., browser=Browser("chromium"))` |
| `AttributeError: AgentHistoryList.history was removed in browser-use 1.0` | Old Browser Use code | `history.number_of_steps()`, `history.final_result()` |
| The lead's answer differs from the researcher's report | The lead rewrites | Tell it to quote facts; judge by parts |
| The researcher returns a long report | It ignored "5 bullets" | Cut the report in code before the lead sees it |

## Exercises

1. Add "Quote each fact exactly as browser_researcher gave it" to the lead's prompt. Check: compare
   the lead's wording with the report.
2. Give the researcher a question with no answer on the site ("Do you sell scooters?"). Check: the
   report says so, and the lead does not invent one.
3. Run `compare_browser_use.py` with `llama3.1:8b`. Check: compare the score with lesson 22's result
   for that model.

Next: lesson 26, browser safety: prompt injection in a page, and an action allow list.
