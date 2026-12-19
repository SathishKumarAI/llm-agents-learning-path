# Lesson 04: structured output

## Goal

At the end of this lesson, you can:

1. Get a typed Python object (a Pydantic model) from a model, not a string that you must parse.
2. Explain the difference between **valid** output and **correct** output.
3. Put the field rules where the model can read them.
4. Catch a wrong value with a validator, and ask the model to repair it.

## Concept

An agent must give data to code: a ticket to a database, a tool call to a function. Code needs a
fixed shape. Text from a model has no fixed shape.

```mermaid
flowchart LR
  E[email text] --> P[prompt + field rules]
  P --> M((model))
  M -->|json_schema: decoder can only write valid JSON| R[raw JSON]
  R --> V{Pydantic validate}
  V -->|ok| T[Ticket object]
  V -->|error| F[send the error back] --> M
```

Three layers stop bad data. Each layer catches what the one before it cannot:

| Layer | What it guarantees | What it cannot see |
|---|---|---|
| `with_structured_output` (`json_schema`) | The JSON has the right keys and types | If the values make sense |
| Field rules in the prompt | The model knows what each field means | Nothing is forced |
| Pydantic validator + repair | A rule in code, checked each time | Only the rules you write |

**How `json_schema` works on Ollama.** The schema goes to the server as a grammar. The decoder can
only pick tokens that keep the JSON valid. So the JSON is always valid. But the model does not
read the schema as text, so the field descriptions do not reach it. You must put them in the
prompt. Step 3 shows the effect.

`with_structured_output` has 3 methods:

| `method` | How it works | Use when |
|---|---|---|
| `json_schema` | The server forces the JSON to match the schema | The provider supports it (default for Ollama and OpenAI) |
| `function_calling` | The schema becomes a tool; the model "calls" it | The provider has tools but no schema mode |
| `json_mode` | The server forces any valid JSON; the schema is only in the prompt | Old models |

## Code walk

| File | What it does |
|---|---|
| `main.py` | `Ticket` schema with a validator, `naive_json` (Step 1), `extract` (Steps 2 to 4) |
| `main.py.md` | Block by block explanation |
| `test_main.py` | Tests the schema, the rules text, and the repair loop with a fake model |

## Run it

```bash
uv run python lessons/04_structured_output/main.py
```

Output from a real run (2026-12-19, `ollama:llama3.1:8b`, `temperature=0`, 5.8 s):

```text
--- Step 1: ask for JSON in words ---
json.loads failed: Expecting value: line 1 column 1 (char 0)
--- Step 2: with_structured_output, no rules in the prompt ---
valid JSON, but the validator said no:   Value error, title is generic; name the broken feature
--- Step 3 and 4: rules in the prompt, and one repair if needed ---
{
  "title": "Mobile App Payment Stuck on Spinning Wheel",
  "priority": "high",
  "product": "Mobile App",
  "steps": ["Opened mobile app on Android phone", "Tapped Pay Now", "Tried three times", "Reinstalled app"]
}
repairs: 0
```

What each step showed:

| Step | Result | Why |
|---|---|---|
| 1. JSON in words | `json.loads` fails | The model wrote "Here is the support ticket extracted as JSON:" and a code fence before the JSON |
| 2. Schema, no rules | Valid JSON, title "Support Ticket", 6 "steps" that are symptoms | The decoder forced the shape, but the model never saw the descriptions |
| 3. Schema + rules | A specific title; 4 steps, each an action the user did | The descriptions are now in the prompt |

These measurements were made while the lesson was built:

- Better field descriptions with no rules in the prompt gave the **same** output as before,
  word for word. That is the proof that the descriptions did not reach the model.
- With the repair loop and no rules, the repair fixed the title ("Mobile App Payment Issue").
  The steps stayed wrong, because no validator checked them. A repair only fixes what a
  validator names.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `json.JSONDecodeError: Expecting value` | The model wrapped the JSON in text | Use `with_structured_output`, not `json.loads` |
| `OutputParserException: Failed to parse Ticket` in `parsing_error` | A validator or a type check failed | Read the error, then repair (Step 4) or fix the prompt |
| Valid but useless values | The model did not see the field meanings | Put `schema_rules(...)` in the prompt |
| `NotImplementedError: with_structured_output is not implemented` | A model class with no tool or schema support (for example the LangChain fakes) | Use a provider model, or a fake that adds it (see `test_main.py`) |

## Exercises

1. Add a validator that rejects a step which starts with "User". Run with `rules=False` and
   `max_repairs=1`. Check: `repairs` is 1, and no step starts with "User".
2. Run with `anthropic:claude-sonnet-5-5` and `rules=False`, if you have a key. Check: compare the
   title with the Ollama title, and say if the descriptions reached the model.
3. Set `max_repairs=0` and give the validator a rule that the model always breaks. Check: you
   get `ValueError: no valid Ticket after 1 attempts`.

Next: lesson 05, runnables and fallbacks.
