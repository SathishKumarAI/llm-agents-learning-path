# `lessons/04_structured_output/test_main.py`

## What this file does
It tests the `Ticket` schema, the rules text, and the repair loop, with no model server.

## Why it exists
The repair loop has 3 paths: success at once, success after a repair, and failure after all
attempts. Each path needs a test, because a bug in a loop often hides in the path you did not run.

## How to think about it
The LangChain fake models do not support `with_structured_output`. They raise
`NotImplementedError` (measured). So the test makes its own small fake. It does what LangChain does
with `include_raw=True`: parse the reply, and return `raw`, `parsed` and `parsing_error`.

## Block by block

### Block 1: the fake

```python
class FakeStructured(FakeMessagesListChatModel):
    """A fake chat model whose with_structured_output parses JSON replies like LangChain does."""

    seen: list[Any] = []

    def with_structured_output(  # type: ignore[override]
        self, schema: type[BaseModel], *, include_raw: bool = False, **kwargs: Any
    ) -> RunnableLambda:
        def run(messages):
            self.seen.append(list(messages))
            raw = self.invoke(messages)
            try:
                return {
                    "raw": raw,
                    "parsed": schema.model_validate_json(str(raw.content)),
                    "parsing_error": None,
                }
            except ValidationError as error:
                return {"raw": raw, "parsed": None, "parsing_error": error}

        return RunnableLambda(run)
```

- **What:** a real chat model class with one method added. It records each message list in `seen`.
- **Why a subclass and not a plain object:** `extract` expects a `BaseChatModel`. A subclass is one,
  so the type checker and the code both accept it.
- **Why `seen`:** the repair test must check what the model received on the second call.
- **Why `# type: ignore[override]`:** the real method has a longer signature. The fake needs fewer
  options, and the comment says that on purpose.

### Block 2: the repair path

```python
model = fake(GENERIC, GOOD)
ticket, repairs = lesson.extract(model, lesson.EMAIL)

assert repairs == 1
assert ticket.title == "Bill payment hangs"
repair_request = model.seen[1][-1].content
assert "title is generic" in repair_request
```

- **What:** the first reply is generic, the second is good. One repair.
- **Why check `seen[1][-1]`:** it is the last message of the second call: the repair request. The
  test proves that the validator's error text reached the model.

### Block 3: the failure path

```python
with pytest.raises(ValueError, match="no valid Ticket after 2 attempts"):
    lesson.extract(fake(GENERIC, GENERIC), lesson.EMAIL)
```

- **What:** two bad replies, `max_repairs=1`, so 2 attempts, then an error.

## Try it

1. In `main.py`, remove `result["raw"],` from the repair messages. Run the tests.
   Check: they still pass. Then say why no test caught it, and write one that does.
