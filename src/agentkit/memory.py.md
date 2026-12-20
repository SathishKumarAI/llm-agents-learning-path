# `src/agentkit/memory.py`

## What this file does
It gives three things for memory: `open_checkpointer(path)` (a SQLite checkpointer),
`thread_ids(saver)` (each saved thread once, newest first), and `compaction(model)` (the
summarization middleware with the repo's defaults).

## Why it exists
The CLI saves each session and lets you `/resume` one. It needs a checkpointer that writes to disk,
and a list of the threads. Each caller would write the same `sqlite3.connect(...)` line with the
same trap (`check_same_thread`). One function, one place.

## How to think about it
A checkpointer is a key-value store: the key is the thread ID (and the step), the value is the
state. SQLite is a file, so it needs no server. For one user on one machine, a file is enough. The
website, with many users at once, uses Postgres (step 34).

## Block by block

### Block 1: open

```python
def open_checkpointer(path: Path = config.MEMORY_PATH) -> SqliteSaver:
    """A checkpointer that saves every step of every thread to one SQLite file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: LangGraph can run graph steps on other threads of this process.
    saver = SqliteSaver(sqlite3.connect(path, check_same_thread=False))
    saver.setup()  # create the tables now, so the file exists before the first chat
    return saver
```

- **Why `check_same_thread=False`:** by default, a SQLite connection refuses use from another
  Python thread. LangGraph can run steps (like parallel tool calls) on other threads.
- **Why `setup()` now:** otherwise the tables are made at the first write. A test checks that the
  file exists at once, so `/resume` on a new machine shows "no threads", not an error.
- **Why `.agent/memory.sqlite`:** the folder is per project, like Claude Code's project data. The
  `.gitignore` rule `*.sqlite` keeps private chats out of git.

### Block 2: the thread list

```python
def thread_ids(saver: SqliteSaver) -> list[str]:
    """Each saved thread once, newest first."""
    seen: dict[str, None] = {}
    for checkpoint in saver.list(None):  # newest checkpoint first
        seen.setdefault(checkpoint.config.get("configurable", {})["thread_id"], None)
    return list(seen)
```

- **What:** walks all checkpoints and keeps the first time each thread ID appears.
- **Why a dict and not a set:** a dict keeps the order of insertion. A set does not. So the newest
  thread is first, which is what `/resume` wants to show.
- **Why `.get("configurable", {})`:** pyright says `configurable` is not a required key of
  `RunnableConfig`. Every checkpoint has it, but the type does not promise it.
- **Cost:** it reads every checkpoint. For thousands of long threads, that is slow. The web API
  (lesson 34) walks the checkpoints the same way. A table of chats is the fix when it gets slow.

### Block 3: compaction

```python
def compaction(
    model: BaseChatModel,
    trigger: tuple[str, int] = ("tokens", config.SUMMARY_TRIGGER_TOKENS),
    keep: int = config.SUMMARY_KEEP_MESSAGES,
) -> Any:
    """Middleware: when the history passes `trigger`, replace old turns with one summary."""
    return SummarizationMiddleware(model, trigger=trigger, keep=("messages", keep))  # type: ignore[arg-type]
```

- **What:** the prebuilt `SummarizationMiddleware`, with the repo's defaults.
- **Why tokens and not messages for the default trigger:** one message can be 10 tokens or 10,000
  (a file). Tokens measure what costs money and fills the context.
- **Why the `type: ignore`:** the middleware wants a `Literal["tokens"]` type. A plain `str` in our
  signature is easier to read. The values are checked by the middleware at run time.
- **What it does to the thread:** it replaces the saved messages (lesson 10 measured: 6 saved
  messages after 7 turns, the first one a summary). The old turns are gone from the thread.

## Try it

1. Open a checkpointer on a temp file, run 3 threads, and print `thread_ids(saver)`. Check: the last
   thread you used is first.
