# `lessons/04_structured_output/main.py`

## What this file does
It gets a support ticket out of an email in three ways: JSON in words (fails), a schema with no
rules (valid but weak), and a schema with rules in the prompt plus a repair loop (good).

## Why it exists
Each tool call in lesson 06 is structured output: the model must give arguments that match a
function. If you know why structured output fails, you know why tool calls fail.

## How to think about it
Separate two questions. **Is it valid?** (the right keys and types). **Is it correct?** (the values
mean what you want). The decoder answers the first. Only the prompt and your validators answer
the second. Karpathy's rule applies: do not trust the model's output; check it with code.

## Block by block

### Block 1: the schema

```python
class Ticket(BaseModel):
    title: str = Field(
        description="What is broken, in under 8 words, naming the feature", max_length=60
    )
    priority: Literal["low", "medium", "high"] = Field(
        description="high if many users are blocked or money is involved"
    )
    product: str = Field(description="The app or service")
    steps: list[str] = Field(
        description="Only the actions the user did, in order. No symptoms.", min_length=1
    )
```

- **What:** the shape of a ticket, as a Pydantic model.
- **Why `Literal` for priority:** only three values are allowed. The decoder cannot write "urgent".
- **Why `min_length=1` on steps:** an empty list is valid JSON, but a ticket with no steps is useless.
- **How to think:** each constraint that JSON Schema can express goes here. The decoder enforces it.

### Block 2: the validator

```python
@field_validator("title")
@classmethod
def title_is_not_generic(cls, value: str) -> str:
    # A rule that JSON Schema cannot express: the schema only sees "a string".
    if value.strip().lower() in GENERIC_TITLES:
        raise ValueError("title is generic; name the broken feature")
    return value
```

- **What:** rejects "Support Ticket" and other empty titles.
- **Why a validator and not a schema rule:** JSON Schema can say "a string of at most 60
  characters". It cannot say "not a generic word". Code can.
- **Why the error text matters:** in Step 4 this text goes back to the model. "name the broken
  feature" tells the model what to do, not only what is wrong.

### Block 3: the naive way

```python
def naive_json(model: BaseChatModel, text: str) -> dict:
    """Step 1: ask for JSON in words, then parse the string. Fragile."""
    reply = model.invoke(
        f"Extract a support ticket from this email as JSON with keys title, priority, product, "
        f"steps.\n\n{text}"
    )
    return json.loads(str(reply.content))
```

- **What:** asks for JSON, then parses the text.
- **Why it is here:** to see it fail. In the real run the model added a sentence and a code fence.
  `json.loads` cannot read them.

### Block 4: the rules as text

```python
def schema_rules(schema: type[BaseModel]) -> str:
    """The field descriptions as lines of text, so the model can read them in the prompt."""
    fields = schema.model_json_schema()["properties"]
    return "\n".join(f"- {name}: {spec.get('description', '')}" for name, spec in fields.items())
```

- **What:** turns each field description into one line: `- title: What is broken, ...`.
- **Why from the schema and not a second text:** one source of truth. If you change a description,
  the prompt changes too.

### Block 5: extract with repair

```python
structured = model.with_structured_output(Ticket, include_raw=True)
...
for attempt in range(max_repairs + 1):
    result = structured.invoke(messages)
    assert isinstance(result, dict)  # include_raw=True gives raw, parsed, parsing_error
    if result["parsing_error"] is None:
        return result["parsed"], attempt
    messages += [
        result["raw"],
        HumanMessage(
            f"That failed validation: {result['parsing_error']}\nReturn corrected JSON."
        ),
    ]
raise ValueError(f"no valid Ticket after {max_repairs + 1} attempts: {result['parsing_error']}")
```

- **What:** tries, and if validation fails, sends the bad answer and the error back, then tries again.
- **Why `include_raw=True`:** without it, a validation error raises an exception, and you lose the
  raw answer. With it, you get `raw`, `parsed` and `parsing_error`, and the code decides.
- **Why the raw answer goes back too:** the model sees what it wrote and what was wrong. This is a
  chat (lesson 02): the history is the context for the repair.
- **Why a limit (`max_repairs`):** a model can fail the same way each time. Without a limit, the
  loop runs and costs money with no end.
- **Why `raise` and not `return None`:** a caller that forgets to check `None` crashes later, far
  from the cause. An exception stops at the cause, with the last error in the message.
- **How to think:** this is the smallest agent loop: act, check, give feedback, act again. Lesson 06
  uses the same loop for tools.

## Try it

1. Change `max_repairs` to 0 in Step 3. Run. Check: it still works, and `repairs: 0`.
2. In `schema_rules`, return `""`. Run Step 3. Check: `repairs: 1`. The first answer had a generic
   title, and the repair fixed it (measured: "Mobile App Payment Issue").
