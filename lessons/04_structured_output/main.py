"""Lesson 04: structured output. Get a typed Python object from a model, not a string to parse.

Owns: the demo for lesson 04.
Does not own: model creation (agentkit.models).

Run:  uv run python lessons/04_structured_output/main.py
"""

import json
import sys
from typing import Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from pydantic import BaseModel, Field, field_validator

from agentkit import config
from agentkit.models import get_model

EMAIL = (
    "Hi team, since this morning when I open the mobile app on my Android phone and try to pay "
    "my electricity bill, it shows a spinning wheel forever after I tap Pay Now. I tried three "
    "times and also reinstalled. Many of my neighbours say the same. Please fix fast, bills are "
    "due tomorrow!"
)

GENERIC_TITLES = {"support ticket", "ticket", "issue", "bug", "problem"}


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

    @field_validator("title")
    @classmethod
    def title_is_not_generic(cls, value: str) -> str:
        # A rule that JSON Schema cannot express: the schema only sees "a string".
        if value.strip().lower() in GENERIC_TITLES:
            raise ValueError("title is generic; name the broken feature")
        return value


def naive_json(model: BaseChatModel, text: str) -> dict:
    """Step 1: ask for JSON in words, then parse the string. Fragile."""
    reply = model.invoke(
        f"Extract a support ticket from this email as JSON with keys title, priority, product, "
        f"steps.\n\n{text}"
    )
    return json.loads(str(reply.content))


def schema_rules(schema: type[BaseModel]) -> str:
    """The field descriptions as lines of text, so the model can read them in the prompt."""
    fields = schema.model_json_schema()["properties"]
    return "\n".join(f"- {name}: {spec.get('description', '')}" for name, spec in fields.items())


def extract(
    model: BaseChatModel, text: str, *, rules: bool = True, max_repairs: int = 1
) -> tuple[Ticket, int]:
    """Steps 2 to 4: typed output, rules in the prompt, a repair loop. Returns (ticket, repairs)."""
    structured = model.with_structured_output(Ticket, include_raw=True)
    prompt = "Extract a support ticket from this email."
    if rules:
        prompt += "\nField rules:\n" + schema_rules(Ticket)
    messages: list[BaseMessage] = [HumanMessage(f"{prompt}\n\nEmail:\n{text}")]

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


def main(argv: list[str]) -> None:
    model = get_model(argv[1] if len(argv) > 1 else config.LLM_MODEL, temperature=0)

    print("--- Step 1: ask for JSON in words ---")
    try:
        print(naive_json(model, EMAIL))
    except json.JSONDecodeError as error:
        print("json.loads failed:", error)

    print("--- Step 2: with_structured_output, no rules in the prompt ---")
    try:
        print(extract(model, EMAIL, rules=False, max_repairs=0))
    except ValueError as error:
        print("valid JSON, but the validator said no:", str(error).splitlines()[-3])

    print("--- Step 3 and 4: rules in the prompt, and one repair if needed ---")
    ticket, repairs = extract(model, EMAIL)
    print(ticket.model_dump_json(indent=2))
    print("repairs:", repairs)


if __name__ == "__main__":
    main(sys.argv)
