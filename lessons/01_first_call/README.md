# Lesson 01: the first model call

## Goal

At the end of this lesson, you can:

1. Say what one LLM call is: an HTTP request with a list of messages, and a reply with text.
2. Make the same call through LangChain.
3. Change the provider (Ollama, Anthropic, OpenAI) with one setting, and no code change.
4. Read the token counts of a reply.

## Concept

An LLM is a function on a server. You send it text. It sends text back. All the rest of this
course (tools, agents, memory, MCP) is code that decides **what text to send** and **what to do
with the reply**.

```mermaid
sequenceDiagram
  participant You as main.py
  participant LC as LangChain (ChatOllama, ChatAnthropic, ...)
  participant S as Model server
  You->>S: Step 1: POST /api/chat {"messages":[{"role":"user","content":"..."}]}
  S-->>You: {"message":{"content":"..."}}
  You->>LC: Step 2: model.invoke("...")
  LC->>S: the same HTTP request, in that provider's format
  S-->>LC: reply JSON
  LC-->>You: AIMessage(content, usage_metadata)
```

Why LangChain, if HTTP is so simple? Each provider has a different request format, a different
error format, and a different way to count tokens. LangChain gives one interface:
`model.invoke(...)` returns an `AIMessage` for each provider. Later, tools and agents depend on
that one interface.

**Tokens.** A model does not read words. It reads tokens: pieces of words, about 4 characters of
English for each token. You pay for tokens (paid providers), and each model has a token limit.
`usage_metadata` tells you how many tokens went in and came out.

## Code walk

| File | What it does |
|---|---|
| `main.py` | `ask_raw`: Step 1, plain HTTP. `ask`: Step 2, LangChain. `main`: runs both |
| `main.py.md` | Block by block explanation of `main.py` |
| `test_main.py` | Tests both steps with no model server |
| `src/agentkit/config.py` | Reads `LLM_MODEL` and `OLLAMA_BASE_URL` from the environment or `.env` |
| `src/agentkit/models.py` | `get_model()`: the one place that creates a chat model |

## Run it

```bash
ollama pull llama3.1:8b
uv run python lessons/01_first_call/main.py
```

Output from a real run (2026-12-19, Ollama 0.40.22, `llama3.1:8b`, 44 s with model load):

```text
--- Step 1: raw HTTP ---
A large language model is a type of artificial intelligence designed to process and generate
human-like language, typically trained on vast amounts of text data ...
--- Step 2: LangChain, model = ollama:llama3.1:8b ---
A large language model is a type of artificial intelligence (AI) that uses complex algorithms
and massive amounts of data to generate human-like text ...
tokens: {'input_tokens': 21, 'output_tokens': 48, 'total_tokens': 69}
```

The two answers are different. The model samples each token, so the same question can get a
different answer each time.

To use another provider, give the name as an argument, or set `LLM_MODEL` in `.env`:

```bash
uv run python lessons/01_first_call/main.py anthropic:claude-sonnet-5-5   # needs ANTHROPIC_API_KEY
uv run python lessons/01_first_call/main.py openai:gpt-5-mini            # needs OPENAI_API_KEY
```

Step 1 runs only for Ollama. The raw HTTP format in `ask_raw` is the Ollama format.

## What can go wrong

Each error below came from a real run on 2026-12-19.

| Error (last line) | Cause | Fix |
|---|---|---|
| `URLError: ... actively refused it` | Ollama is not running, or `OLLAMA_BASE_URL` is wrong | Start Ollama. Run `curl localhost:11434/api/version` |
| `HTTPError: HTTP Error 404: Not Found` | The Ollama model is not pulled | Run `ollama pull <model>` |
| `ValueError: Unable to infer model provider for model='nope:x'` | The provider name before `:` is wrong | Use a name from the "Supported providers" list in the error |
| `TypeError: Anthropic authentication failed: no API key` | `ANTHROPIC_API_KEY` is not set | Put the key in `.env`. Never put it in code |

## Exercises

1. Change `QUESTION` in `main.py`. Run the lesson 3 times. Check: the answers are different.
2. Run with `ollama:qwen2.5-coder:14b` (or another model from `ollama list`). Compare the
   `output_tokens` of the two models. Check: you can say which model is shorter.
3. In `ask_raw`, print the full JSON reply, not only `["message"]["content"]`. Find the field that
   holds the token count. Check: it matches `usage_metadata` from Step 2 for the same model.

Next: lesson 02, messages and prompts.
