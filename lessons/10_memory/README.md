# Lesson 10: memory

## Goal

At the end of this lesson, you can:

1. Keep each conversation in a **thread**, saved to a SQLite file, so it survives a restart.
2. Keep threads apart, and list the saved threads (the CLI's `/resume` uses this).
3. Measure what memory costs: the input tokens of each turn.
4. Summarize old turns with `SummarizationMiddleware`, and say when it saves tokens and when not.

## Concept

Lesson 02 showed that a model has no memory: the app sends the history again on each call. An
agent does the same, and the history also holds every tool call and tool result. Something must
**store** that history between calls, and between runs of the program. In LangGraph, that is the
**checkpointer**.

```mermaid
flowchart LR
  U["invoke(message, thread_id='ada')"] --> L["load the thread's last state"] --> A["agent runs: model, tools ..."] --> S["save each step (checkpoint)"] --> F[("memory.sqlite")]
  F --> L
```

| Idea | What it is | In code |
|---|---|---|
| Thread | One conversation, with an ID | `{"configurable": {"thread_id": "ada"}}` |
| Checkpoint | The saved state after each step of a run | written by the checkpointer |
| Checkpointer | Where checkpoints go | `InMemorySaver` (lesson 09), `SqliteSaver` (here), Postgres (step 34) |
| Compaction | Replace old turns with a summary | `SummarizationMiddleware` |

**The cost of memory.** Each turn sends the whole thread. So the input tokens grow with each turn,
and a long chat gets slow and expensive, and at last it passes the model's context limit.
Compaction keeps the last few messages as they are and replaces the rest with one summary.

## Code walk

| File | What it does |
|---|---|
| `main.py` | Step 1 restart, Step 2 long chat, Step 3 long chat with compaction |
| `src/agentkit/memory.py` | `open_checkpointer`, `thread_ids`, `compaction` |
| `test_main.py`, `tests/test_memory.py` | Restart, threads apart, thread list, compaction, token counts |

## Run it

```bash
uv run python lessons/10_memory/main.py
```

Output from a real run (2026-12-19, `ollama:llama3.1:8b`, `temperature=0`, 18.5 s):

```text
--- Step 1: save a thread, then 'restart' with a new checkpointer on the same file ---
A: Your locker code is 4417.
A (new thread): It's 3421, but you might want to double-check with the school office to confirm.
threads in the file: ['bob', 'ada']
--- Step 2: a long chat, no compaction: input tokens on each turn ---
tokens: [38, 80, 113, 156, 196, 237, 282] | last answer: Your name is Ada, you work as a nurse, and your cat's name is Turing.
--- Step 3: the same chat with compaction (summarize past 6 messages, keep 2) ---
tokens: [38, 80, 113, 150, 188, 206, 252] | last answer: Your name is Ada, you work as a nurse, and your cat's name is Turing.
saved messages: 6
summary starts: Here is a summary of the conversation to date:
## SESSION INTENT ...
## SUMMARY
* The user's name is Ada, and they live in Avalon.
* Ada works as a nurse at night.
* Ada has a cat named Turing. ...
```

What this run shows:

| Observation | Meaning |
|---|---|
| The second checkpointer knew "4417" | The thread was in the file, not in the program |
| Thread `bob` answered "3421" | A new thread has no memory, and the model **invented** a code instead of saying "I do not know". Lesson 28 (evals) tests for this |
| No compaction: +about 41 tokens each turn | Cost grows with each turn, with no limit |
| Compaction: 252 against 282 on the last turn (11% less) | Small, because these turns are short and the summary template is long |
| The last answer was still right after compaction | The summary kept the facts |

**When compaction pays.** Here each turn is about 40 tokens, and the summary is about 150. A coding
agent's turns hold file contents and test output of thousands of tokens. There, a summary of a few
hundred tokens replaces many thousands. That is why the default trigger in `config.py` is
3000 tokens, not 6 messages. A summary also costs one extra model call each time it runs.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| The agent forgets after a restart | `InMemorySaver`, or a new `thread_id` | Use `open_checkpointer(path)` and the same `thread_id` |
| Two users see each other's chat | They share a `thread_id` | One thread ID for each conversation (the website: for each user and chat) |
| `sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread` | `sqlite3.connect` without `check_same_thread=False` | Use `open_checkpointer` |
| The model "remembers" a fact it never got | It invents (the `bob` thread) | Tell it to say "I do not know"; test it with evals |
| A summary drops a fact | Summaries lose detail | Keep more messages (`keep`), or save key facts outside the chat |

## Exercises

1. Run the lesson two times with the same file: change `tempfile.mkdtemp()` to a fixed folder. In
   the second run, skip the "Remember this" line. Check: the code is still known.
2. Change the system prompt to "If you do not know, say you do not know." Run Step 1. Check: the
   `bob` thread no longer invents a code (measured: "I don't know.").
3. Make each turn in `TURNS` 5 times longer (repeat the sentence). Run Steps 2 and 3. Check: the
   saving from compaction is larger than 11% (measured: 31%, 292 against 424 tokens).

Next: lesson 11, data: a SQLite database, CSV files, and a read-only SQL tool.
