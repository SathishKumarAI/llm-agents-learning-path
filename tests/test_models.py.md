# `tests/test_models.py`

## What this file does
It tests the three rules of `get_model()`: the default name, the Ollama URL, and that an explicit
name wins.

## Why it exists
`get_model()` is used by every lesson and app. If its default breaks, everything uses the wrong
model, and nothing says so.

## How to think about it
Creating a `ChatOllama` does not call the server. So these tests need no Ollama and no network.
Each test changes one setting with `monkeypatch` and checks one attribute.

## Block by block

### Block 1: the default comes from the setting

```python
monkeypatch.setattr(config, "LLM_MODEL", "ollama:tiny-test-model")
model = get_model()
assert isinstance(model, ChatOllama)
assert model.model == "tiny-test-model"
```

- **What:** with no argument, `get_model` uses `config.LLM_MODEL`.
- **Why `monkeypatch`:** it puts the old value back after the test. Then your own `.env` cannot
  change the result.
- **Why `isinstance` before `.model`:** `get_model` returns `BaseChatModel`, which has no `model`
  field. The `isinstance` check proves the class, and it tells the type checker the class too.

### Block 2: the Ollama URL

```python
monkeypatch.setattr(config, "OLLAMA_BASE_URL", "http://ollama.test:1234")
model = get_model("ollama:tiny-test-model")
assert model.base_url == "http://ollama.test:1234"
```

- **What:** the Ollama model gets the URL from the settings.
- **Why `.test`:** the `.test` domain is reserved and never resolves. If a bug sends a request,
  it fails at once and does not reach a real host.

### Block 3: explicit name wins

```python
monkeypatch.setattr(config, "LLM_MODEL", "ollama:from-setting")
model = get_model("ollama:from-argument")
assert model.model == "from-argument"
```

- **What:** an argument beats the setting.
- **How to think:** each rule in a function's docstring gets one test. Then the docstring cannot
  lie for long.

## Try it

1. In `models.py`, delete the `setdefault` line. Run `uv run pytest tests/test_models.py`.
   Check: only the URL test fails. Then put the line back.
