"""Lesson 02: messages, prompt templates, chat history, and few-shot examples.

Owns: the demo for lesson 02.
Does not own: model creation (agentkit.models).

Run:  uv run python lessons/02_messages_prompts/main.py
      uv run python lessons/02_messages_prompts/main.py anthropic:claude-sonnet-5-5
"""

import sys

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from agentkit import config
from agentkit.models import get_model

# One template for every call: the rules, then the past turns, then the new question.
PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "You are a {role}. Answer in at most {max_words} words."),
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ]
)

# Few-shot: show the model 3 solved examples as if they were past turns.
FEW_SHOT: list[BaseMessage] = [
    HumanMessage("fixed the crash on login when the password is empty"),
    AIMessage("fix(auth): handle an empty password on login"),
    HumanMessage("added a button to export the report as csv"),
    AIMessage("feat(report): add CSV export"),
    HumanMessage("the readme had the wrong install command"),
    AIMessage("docs(readme): correct the install command"),
]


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


def commit_subject(model: BaseChatModel, description: str) -> str:
    """Turn a plain description into a Conventional Commits subject, learned from FEW_SHOT."""
    role = "git commit writer. Reply with only a Conventional Commits subject line, nothing else"
    text, _ = chat(model, FEW_SHOT, description, role=role, max_words=12)
    return text.strip()


def main(argv: list[str]) -> None:
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)

    print("--- Step 1: no history. The model forgets between calls ---")
    chat(model, [], "My name is Ada.")
    text, _ = chat(model, [], "What is my name?")
    print(text)

    print("--- Step 2: send the history. Now the model 'remembers' ---")
    _, history = chat(model, [], "My name is Ada.")
    text, history = chat(model, history, "What is my name?")
    print(text)
    print("messages sent in the last call:", [m.type for m in history[:-1]], "+ system")

    print("--- Step 3: few-shot. 3 examples teach the output format ---")
    print(commit_subject(model, "the search page was slow, so I added a cache for the results"))


if __name__ == "__main__":
    main(sys.argv)
