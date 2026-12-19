# Lesson 02: messages and prompts

## Goal

At the end of this lesson, you can:

1. Name the three message roles (`system`, `human`, `ai`) and say what each one does.
2. Explain why a model has no memory, and how a chat app makes it look like it has one.
3. Write a prompt template with variables and a place for the chat history.
4. Teach a model an output format with few-shot examples.

## Concept

**A model is stateless.** It has no memory between two calls. Each call sends the full list of
messages, and the model reads all of it from the start. A chat app "remembers" only because it
sends the old turns again, each time.

```mermaid
flowchart LR
  S["system<br/>the rules"] --> H["history<br/>human, ai, human, ai ..."] --> Q["human<br/>the new question"] --> M((model)) --> A["ai<br/>the reply"]
  A -. "append, then send all again next time" .-> H
```

| Role | Who writes it | What it is for |
|---|---|---|
| `system` | You, the developer | Rules for the whole chat: the role, the format, the limits |
| `human` | The user | The questions |
| `ai` | The model | The replies. You can also write `ai` messages yourself, as examples |

**Few-shot.** You can write `human` and `ai` messages that never happened. The model reads them as
past turns and copies their pattern. Three good examples often teach a format better than a long
rule in the system message.

**Cost.** Because each call sends the whole history again, a long chat costs more tokens on each
turn. Lesson 10 shortens old history with a summary.

## Code walk

| File | What it does |
|---|---|
| `main.py` | `PROMPT`: the template. `chat`: one turn. `FEW_SHOT` and `commit_subject`: the few-shot demo |
| `main.py.md` | Block by block explanation of `main.py` |
| `test_main.py` | Tests the message order, the history, and the few-shot pairs with a fake model |

## Run it

```bash
uv run python lessons/02_messages_prompts/main.py
```

Output from a real run (2026-12-19, `ollama:llama3.1:8b`, `temperature=0`, 26.8 s):

```text
--- Step 1: no history. The model forgets between calls ---
I don't have any information about your name. I'm a new conversation, and I don't retain any
information from previous conversations.
--- Step 2: send the history. Now the model 'remembers' ---
Your name is Ada.
messages sent in the last call: ['human', 'ai', 'human'] + system
--- Step 3: few-shot. 3 examples teach the output format ---
perf(search): implement caching for search results
```

The same Step 3 task with no examples (same model, same system message):

```text
"feat(search): added cache to improve search page performance and speed"
```

| | With 3 examples | With no examples |
|---|---|---|
| Quote marks | no | yes, which breaks a `git commit -m` |
| Verb form | imperative ("implement") | past tense ("added") |
| Type | `perf` (correct for a speed fix) | `feat` |

The examples never used `perf`. The model still picked it, because the examples showed it the
Conventional Commits format, and the model already knew the types.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `KeyError: Input to ChatPromptTemplate is missing variables {'history', 'max_words'}` | A template variable has no value | Give each name in `PROMPT.input_variables` |
| The model "forgets" what you said | You did not send the history | Pass the history that `chat` returned into the next call |
| The model copies an example too closely | Your examples are all alike | Use different examples that share only the format |
| Each turn is slower and costs more | The history grows on each turn | Lesson 10: summarize old turns |

## Exercises

1. In Step 2, pass `history[:1]` (only "My name is Ada.") into the second call, not `history`.
   Check: the model still knows the name. Then explain why the `ai` reply was not needed.
2. Change the system message to "Answer in at most {max_words} words, in French." Run the lesson.
   Check: all 3 steps answer in French.
3. Add a fourth example to `FEW_SHOT` with type `refactor`. Run
   `uv run pytest lessons/02_messages_prompts`. Check: the pairs test still passes.

Next: lesson 03, streaming.
