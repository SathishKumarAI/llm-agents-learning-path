# `lessons/02_messages_prompts/main.py`

## What this file does
It shows three ideas in three steps: a model forgets between calls, history fixes that, and
few-shot examples teach a format.

## Why it exists
Each later lesson sends a list of messages: tools (06), agents (07), memory (10). If you know the
list, you can read what an agent sends, and you can find why it did a wrong thing.

## How to think about it
Karpathy's view: a chat model is a document completer. You give it a document that looks like a
chat, and it writes the next `ai` turn. So the only thing you control is the document:

- **system**: the rules at the top of the document.
- **history**: what happened before. It can be real or made up (few-shot).
- **question**: the last line, which the model answers.

The simplest version is a Python list of messages. `ChatPromptTemplate` adds names for the parts
that change, so that one template serves each call.

## Block by block

### Block 1: the template

```python
PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "You are a {role}. Answer in at most {max_words} words."),
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ]
)
```

- **What:** a template with 3 parts. `{role}`, `{max_words}` and `{question}` are text slots.
  `MessagesPlaceholder("history")` is a slot for a list of messages.
- **Why a template and not an f-string:** an f-string makes one string. A template makes a list of
  typed messages, and it fails with a clear `KeyError` if a variable is missing.
- **Why `max_words`:** a short answer is fast on a local model and easy to read in a lesson. It
  also shows that the system message controls the reply.
- **How to think:** put what stays the same in the template. Put what changes in a variable.

### Block 2: few-shot examples

```python
FEW_SHOT: list[BaseMessage] = [
    HumanMessage("fixed the crash on login when the password is empty"),
    AIMessage("fix(auth): handle an empty password on login"),
    ...
]
```

- **What:** 3 pairs of a made-up question and a correct answer.
- **Why messages and not text in the system prompt:** the model reads `ai` messages as its own past
  answers. It copies its own past style more closely than a rule that describes the style.
- **Why 3 different types (`fix`, `feat`, `docs`):** if all examples had `fix`, the model could learn
  "always write `fix`". Different examples teach the format, not one value.
- **Built-in option:** `FewShotChatMessagePromptTemplate` builds these pairs from a list of dicts.
  It helps when you choose examples at run time. Here a plain list is shorter.

### Block 3: one chat turn

```python
def chat(
    model: BaseChatModel,
    history: list[BaseMessage],
    question: str,
    role: str = "helpful assistant",
    max_words: int = 30,
) -> tuple[str, list[BaseMessage]]:
    """Send the whole history plus the question. Return the reply and a new, longer history."""
    messages = PROMPT.invoke(
        {"role": role, "max_words": max_words, "history": history, "question": question}
    ).to_messages()
    reply = model.invoke(messages)
    return str(reply.content), [*history, HumanMessage(question), reply]
```

- **What:** fills the template, sends the messages, and returns the reply and a new history.
- **Why `[*history, ...]` and not `history.append(...)`:** `append` changes the caller's list. Then
  two chats that share a list mix their turns. A new list cannot do that. A test checks it.
- **Why the history holds `reply` and not `AIMessage(text)`:** `reply` keeps all its fields: token
  counts and, in lesson 06, tool calls. A new message would lose them.
- **Why the system message is not in the history:** the template adds it on each call. If it were
  in the history too, the model would get it two times.
- **How to think:** a function that returns new state, and does not change its input, is easy to
  test and safe to call again.

### Block 4: the few-shot task

```python
def commit_subject(model: BaseChatModel, description: str) -> str:
    """Turn a plain description into a Conventional Commits subject, learned from FEW_SHOT."""
    role = "git commit writer. Reply with only a Conventional Commits subject line, nothing else"
    text, _ = chat(model, FEW_SHOT, description, role=role, max_words=12)
    return text.strip()
```

- **What:** uses the examples as the history, so the model sees 3 solved tasks before the real one.
- **Why `.strip()`:** models often add a space or a new line at the end. Code that uses the result
  (a `git commit -m`) must not get them.
- **How to think:** few-shot is history that you write yourself. The same `chat` function does
  both jobs.

### Block 5: main

```python
model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)
```

- **What:** makes the model with `temperature=0`.
- **Why `temperature=0`:** temperature controls how random each token choice is. At 0, the model
  takes the most likely token, so the answers change less from run to run. That makes the
  three steps easier to compare. It is not a promise of the same answer each time.

The three steps then call `chat` with no history, with history, and with `FEW_SHOT`.

## What can go wrong

See the table in `README.md`. Each row came from a real run or a test.

## Try it

1. Change `[*history, HumanMessage(question), reply]` to
   `history.append(HumanMessage(question)); history.append(reply)` and return `history`.
   Run `uv run pytest lessons/02_messages_prompts`. Check: the "does not change" test fails.
   Then change it back.
2. Print `PROMPT.input_variables`. Check: it lists `history`, `max_words`, `question` and `role`.
