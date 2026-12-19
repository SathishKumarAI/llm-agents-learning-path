# Lesson 03: streaming

## Goal

At the end of this lesson, you can:

1. Stream a reply, so the user sees text while the model writes it.
2. Measure the two numbers that matter: time to first token, and total time.
3. Add stream chunks into one full message, with its token counts.
4. Run two streams at the same time with `async`, as a web server does.

## Concept

A model writes one token at a time. With `invoke`, your code gets nothing until the last token.
With `stream`, your code gets each piece as soon as it exists.

```mermaid
sequenceDiagram
  participant U as User
  participant A as Your code
  participant M as Model
  A->>M: invoke(question)
  Note over M: writes 42 tokens
  M-->>A: the whole reply
  A-->>U: all text at once (user waited the full time)
  A->>M: stream(question)
  M-->>A: chunk 1
  A-->>U: chunk 1 (user sees text at once)
  M-->>A: chunk 2 ... chunk n
  A-->>U: chunk 2 ... chunk n
```

The total time is the same. What changes is the **time to first token** (TTFT). A user feels TTFT
as "speed". Each chat app, Claude Code and claude.ai stream for this reason.

**Chunks add up.** Each chunk is an `AIMessageChunk`. `chunk_a + chunk_b` joins the text, the token
counts and (lesson 06) the tool calls. The sum of all chunks is the full message.

**Async.** A web server has many users. If it waits for one stream, the other users wait too.
`async for chunk in model.astream(...)` lets one Python process read many streams at once. But
async only helps your code. If the model server can do one request at a time, the users still
share it.

## Code walk

| File | What it does |
|---|---|
| `main.py` | Step 1 `invoke`, Step 2 stream, Step 3 two async streams at once |
| `src/agentkit/streaming.py` | `stream_reply()`: the stream loop with timings, used by the CLI later |
| `test_main.py`, `tests/test_streaming.py` | Tests with a fake model that streams word by word |

## Run it

```bash
uv run python lessons/03_streaming/main.py
```

Output from a real run (2026-12-19, `ollama:llama3.1:8b`, `temperature=0`, after one warm-up call):

```text
[the user waited 0.34 s before the first word]
[first token 0.01 s, done 0.34 s]
[tokens] {'input_tokens': 18, 'output_tokens': 42, 'total_tokens': 60}
[both done in 0.86 s; first token for each user: 0.30 s, 0.49 s]
```

| | invoke | stream |
|---|---|---|
| Time before the user sees text | 0.34 s | 0.01 s |
| Total time | 0.34 s | 0.34 s |

On a paid model with a long answer, the total is often 10 s to 30 s. The difference between "wait
30 s" and "see text at once" is the reason to stream.

### Why the warm-up call

The first version of this lesson had no warm-up. Step 1 took 2.48 s and Step 2 took 0.33 s. That
looked like a large win for streaming, but it was not a fair test. A measurement showed it:

| Call (same process) | Time |
|---|---|
| 1st: "lines about mountains" | 2.59 s |
| 2nd: the same question | 0.38 s |
| 3rd: a different question | 0.38 s |

A different question was as fast as the repeat. So the extra 2.2 s was not a cache of the
question. It was the cost of the first call in the process. Rule: before you time something,
run it one time and do not count that run.

### Step 3: two users

In a cold run (no warm-up), the second user got the first token after 6.16 s. After the warm-up
it was 0.49 s. One local model server shares one GPU, so the second user can wait. A real service
runs more servers, or a provider that serves many requests at once.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `httpx.ConnectError: ... actively refused it` | Ollama is not running | Start Ollama. Lesson 01 gets `URLError` because it uses `urllib`; LangChain uses `httpx` |
| The text appears all at once | The terminal holds output until a new line | Use `print(..., end="", flush=True)` |
| `usage_metadata` is `None` after a stream | You kept only the last chunk | Add all chunks: `full = full + chunk` |
| Timings look too good or too bad | The first call in a process includes warm-up | Do one warm-up call before you time |

## Exercises

1. Remove `flush=True` in Step 2. Run the lesson. Check: you can say if the text still appears
   piece by piece on your terminal.
2. Change Step 3 to ask 4 questions at once. Check: print the 4 first-token times, and say which
   user waited the longest.
3. Delete the warm-up line. Run 2 times. Check: Step 1 is slower on the run where the model was
   not loaded.

Next: lesson 04, structured output.
