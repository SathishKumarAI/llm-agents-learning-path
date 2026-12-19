# Lesson 06: tools, and the agent loop by hand

## Goal

At the end of this lesson, you can:

1. Turn a Python function into a tool with `@tool`, and read the schema the model gets.
2. Explain what a tool call is: structured output (lesson 04) that names a function.
3. Write the agent loop by hand: call the model, run the tools, send the results back, repeat.
4. Make the loop safe: tool errors go back to the model, unknown tools are refused, steps have a limit.
5. Measure which model calls tools well, with tasks that have known answers.

## Concept

**A model cannot run code.** It can only write text. A "tool call" is the model writing
`{"name": "city_population", "args": {"city": "Avalon"}}` in a fixed format. **Your** code reads
that, runs the function, and sends the result back as a new message. Then the model writes again.

```mermaid
sequenceDiagram
  participant L as Your loop (run_agent)
  participant M as Model
  participant T as Tools
  L->>M: system + question + tool schemas
  M-->>L: AIMessage(tool_calls=[city_population(Avalon), city_population(Brightwater)])
  L->>T: city_population("Avalon"), city_population("Brightwater")
  T-->>L: 312450, 48210
  L->>M: ... + ToolMessage(312450) + ToolMessage(48210)
  M-->>L: AIMessage("312450 + 48210 = 360660")  (no tool_calls: done)
```

That loop is an agent. Claude Code is this loop with file and shell tools, a permission check,
and a long system prompt. Lesson 07 swaps this loop for LangChain's `create_agent`, which is the
same loop with more features.

**What the model sees.** `@tool` reads the function name, the type hints and the docstring:

```text
name: city_population
description: Return the population of a city in the company database.
parameters: {"city": {"type": "string"}}   required: ["city"]
```

The model chooses a tool **only** from this text. A vague docstring gives wrong tool choices.

**Each `ToolMessage` has a `tool_call_id`.** It links the result to the call. A model can ask for
3 tools in one reply; the IDs tell it which result is which.

## Code walk

| File | What it does |
|---|---|
| `main.py` | `city_population`, the `calculator` (from `agentkit.tools`, since lesson 07), and `run_agent()` |
| `compare_models.py` | 6 tasks with known answers; scores each model you name |
| `test_main.py` | Tests the tools and each path of the loop with `agentkit.testing.fake_model` |
| `src/agentkit/testing.py` | `ToolCallingFake`: a fake model that accepts `bind_tools` (the LangChain fakes do not) |

## Run it

```bash
uv run python lessons/06_tools_manual_loop/main.py
```

Output from a real run (2026-12-19, `ollama:llama3.1:8b`, `temperature=0`, 4.9 s). IDs shortened:

```text
--- What is the population of Avalon plus Brightwater? ---
  human: What is the population of Avalon plus Brightwater?
     ai: [city_population(Avalon), city_population(Brightwater),
          calculator('(2 + city_population(city="Avalon") + city_population(city="Brightwater"))')]
   tool: 312450
   tool: 48210
   tool: Error: only numbers and + - * / % ** ( ) are allowed
     ai: ... 312450 + 48210 = 360660
--- What is the population of Atlantis? ---
     ai: [city_population(Atlantis)]
   tool: Error: "unknown city 'Atlantis'; known cities: Avalon, Brightwater, Cedar Falls"
     ai: Unfortunately, ... Atlantis is a mythological place ... it does not have a population.
```

Three things to see in this run:

1. **Parallel calls cannot use each other's results.** The model asked for 3 tools in one reply.
   The third tried to use the first two inside `calculator`, but those results did not exist yet.
2. **The safe calculator refused code.** The text `city_population(city="Avalon")` reached
   `calculator`. With `eval()`, that is code execution chosen by the model. With `ast` parsing,
   it is an error message, and the model did the sum itself.
3. **Tool errors are information.** The Atlantis error went back to the model, not to a crash.
   The model used it, but then added facts from its own memory. Lesson 28 (evals) catches that.

### Which local model calls tools well

```bash
uv run python lessons/06_tools_manual_loop/compare_models.py \
  ollama:llama3.1:8b ollama:qwen2.5-coder:14b ollama:gpt-oss:20b ollama:qwen38-27b
```

Measured on 2026-12-19, one local GPU, `temperature=0`, after a warm-up for each model:

| Model | Correct | Tool calls | Tool calls not needed | Time for 6 tasks |
|---|---|---|---|---|
| `llama3.1:8b` | 5/6 | 10 | 1 | 3.4 s |
| `qwen2.5-coder:14b` | 3/6 | 0 | 0 | 5.4 s |
| `gpt-oss:20b` | 4/6 | 8 | 0 | 10.7 s |
| `qwen38-27b` | **6/6** | 9 | 0 | 24.3 s |

- `qwen2.5-coder:14b` made **zero** tool calls. It wrote the calls as JSON **text** in `content`:
  `{"name": "city_population", "arguments": {"city": "Avalon"}}`. The loop sees no `tool_calls`,
  so it takes that text as the answer. A model that is good at code is not always good at tools.
- `llama3.1:8b` stays the default: it is fast, 4.9 GB, and 5/6. Use `qwen38-27b` when accuracy
  matters more than speed and your GPU has room (11 GB).
- 6 tasks is a small test. Lesson 28 (evals) grows it and runs it in CI.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| The answer is JSON text like `{"name": ...}` | The model writes tool calls as text, not as `tool_calls` | Use another model (see the table) |
| `Error: only numbers and ...` | The model put code or names in `calculator` | Nothing: the refusal is the safety. The model reads it |
| `RuntimeError: no answer after 6 model calls` | The model calls tools forever | The limit worked. Read `messages` to see the loop |
| `NotImplementedError` from `bind_tools` in a test | A LangChain fake model | Use `agentkit.testing.fake_model` |
| The model invents a value | The tool said "unknown", the model filled the gap | Say "use only tool results" in the system message; check with evals |

## Exercises

1. Add a tool `days_between(start: str, end: str) -> int` (ISO dates). Ask "How many days from
   2026-01-01 to 2026-12-19?". Check: the answer has 352.
2. Change the `city_population` docstring to "Return a number." Run `compare_models.py` for
   `llama3.1:8b`. Check: the score changes, and you can say why.
3. Add "Use only tool results. If a tool says unknown, say unknown." to `SYSTEM`. Run the Atlantis
   question. Check: the answer has no mythology.

Next: lesson 07, `create_agent` and middleware.
