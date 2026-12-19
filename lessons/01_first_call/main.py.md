# `lessons/01_first_call/main.py`

## What this file does
It asks a model one question two times: first with plain HTTP, then with LangChain. It prints the
two answers and the token counts.

## Why it exists
Before you use an abstraction, see what it hides. If you know that a model call is one HTTP
request, then an error like `404` or `connection refused` is easy to read.

## How to think about it
Karpathy's method: build the smallest version by hand, then use the library.

- **Simplest version:** 15 lines of stdlib `urllib` that POST JSON and read one field.
- **Real version:** LangChain does the same, plus a common message type, token counts, retries
  and one interface for 30 providers.

Ask yourself at each line: "Is this the request, the reply, or glue?"

## Block by block

### Block 1: imports

```python
import json
import sys
import urllib.request

from langchain_core.language_models import BaseChatModel

from agentkit import config
from agentkit.models import get_model
```

- **What:** stdlib for Step 1, LangChain and `agentkit` for Step 2.
- **Why `urllib` and not `requests` or `httpx`:** `urllib` is in the standard library. You see that
  an LLM call needs no special package.
- **Why `BaseChatModel`:** it is the type that each LangChain chat model has. `ask` accepts any of
  them: `ChatOllama`, `ChatAnthropic`, `ChatOpenAI`, or a fake model in a test.

### Block 2: the question

```python
QUESTION = "In one sentence: what is a large language model?"
```

- **What:** the prompt, in one constant.
- **Why "in one sentence":** a short answer is fast on a local model, and easy to compare.

### Block 3: Step 1, raw HTTP

```python
def ask_raw(question: str, model: str, base_url: str = config.OLLAMA_BASE_URL) -> str:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": question}],
        "stream": False,
    }
    request = urllib.request.Request(
        f"{base_url}/api/chat",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())["message"]["content"]
```

- **What:** builds the JSON body, sends a POST to Ollama's `/api/chat`, reads
  `message.content` from the reply.
- **Why `messages` is a list:** a chat is a list of turns. Each turn has a `role` (`user`,
  `assistant`, `system`) and `content`. This one shape is the base of all chat models. Lesson 02
  adds more turns.
- **Why `"stream": False`:** Ollama streams by default: it sends one JSON line for each token.
  `False` asks for one reply at the end. Lesson 03 uses streaming.
- **Why `timeout=120`:** the first call loads the model into memory. That can take 30 s or more.
  Without a timeout, a dead server can block the program for a long time.
- **How to think:** a model call has three parts: where (URL), what (JSON body), and which field
  of the reply holds the answer. Each provider has its own three parts.

### Block 4: Step 2, LangChain

```python
def ask(model: BaseChatModel, question: str) -> tuple[str, dict]:
    reply = model.invoke(question)
    return str(reply.content), dict(reply.usage_metadata or {})
```

- **What:** one call, `invoke`. It returns an `AIMessage`.
- **Why the model is an argument:** the function does not create the model. Then a test can give a
  fake model, and `main` can give any real one. This is "dependency injection" in one line.
- **Why `str(reply.content)`:** `content` can be a string or a list of parts (text, image, tool
  call). For a plain question it is a string.
- **Why `or {}`:** some providers do not send token counts. Then `usage_metadata` is `None`.

### Block 5: main

```python
def main(argv: list[str]) -> None:
    name = argv[1] if len(argv) > 1 else config.LLM_MODEL

    if name.startswith("ollama:"):
        print("--- Step 1: raw HTTP ---")
        print(ask_raw(QUESTION, model=name.removeprefix("ollama:")))

    print(f"--- Step 2: LangChain, model = {name} ---")
    text, usage = ask(get_model(name), QUESTION)
    print(text)
    print("tokens:", usage)
```

- **What:** picks the model name, runs Step 1 for Ollama only, then runs Step 2.
- **Why Step 1 only for Ollama:** `ask_raw` speaks the Ollama format. Anthropic and OpenAI use
  other URLs, headers and JSON. That difference is the reason LangChain exists.
- **Why `argv` is an argument:** a test can call `main(["x", "ollama:foo"])` with no shell.
- **Why no `try/except`:** in a lesson, the full error is the lesson. "What can go wrong" in the
  README lists each real error and its fix.

## What can go wrong

See the table in `README.md`. Each row came from a real run.

## Try it

1. Change `"stream": False` to `True`. Run the lesson. Read the error. Check: you can say why
   `json.loads` fails on many JSON lines.
2. Remove `timeout=120`. Stop Ollama, then run. Check: compare how long it takes to fail.
