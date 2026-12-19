# `lessons/01_first_call/test_main.py`

## What this file does
It tests `ask` and `ask_raw` from lesson 01 with no model server and no API key.

## Why it exists
CI has no model. If a test needs a real model, CI cannot run it, and the test stops being a test.

## How to think about it
Test **your** code, not the model. The model's answer changes each run. Your code's job is fixed:
send the right request, read the right field. So replace the model with a fake that gives a known
answer, and check what your code does with it.

## Block by block

### Block 1: load the lesson file

```python
_spec = importlib.util.spec_from_file_location("lesson01_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)
```

- **What:** imports `main.py` from the same folder, by its path.
- **Why not `import main`:** a lesson folder is not a package (its name starts with a digit, so
  `import 01_first_call` is a syntax error). Each lesson also has a `main.py`, so the names clash.
  Loading by path gives each lesson its own module name.

### Block 2: test `ask` with a fake model

```python
usage = {"input_tokens": 12, "output_tokens": 5, "total_tokens": 17}
model = GenericFakeChatModel(
    messages=iter([AIMessage(content="An LLM.", usage_metadata=usage)])
)
text, tokens = lesson.ask(model, "What is an LLM?")
```

- **What:** `GenericFakeChatModel` returns the next message from the list each time you call it.
- **Why a LangChain fake and not a mock:** the fake is a real `BaseChatModel`. It goes through the
  same `invoke` code as `ChatOllama`. A mock only pretends.

### Block 3: test `ask_raw` with a fake `urlopen`

```python
def fake_urlopen(request, timeout):
    sent["url"] = request.full_url
    sent["body"] = json.loads(request.data)
    return io.BytesIO(json.dumps({"message": {"content": "Hello."}}).encode())


monkeypatch.setattr(lesson.urllib.request, "urlopen", fake_urlopen)
```

- **What:** replaces the network call. The fake records the request and returns a fixed reply.
- **Why `io.BytesIO`:** `urlopen` returns an object with `.read()`, and it works in a `with` block.
  `BytesIO` does both.
- **How to think:** check both sides. The **request** must be right (URL, `messages`,
  `stream: false`). The **reply** must be read from the right field.

## Try it

1. In `main.py`, change `/api/chat` to `/api/generate`. Run `uv run pytest lessons`.
   Check: the URL test fails. Then change it back.
