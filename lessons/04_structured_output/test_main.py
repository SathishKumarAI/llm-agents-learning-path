import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, ValidationError

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson04_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

GOOD = {
    "title": "Bill payment hangs",
    "priority": "high",
    "product": "Android app",
    "steps": ["Tap Pay Now"],
}
GENERIC = {**GOOD, "title": "Support Ticket"}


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


def fake(*replies: dict) -> FakeStructured:
    return FakeStructured(responses=[AIMessage(json.dumps(r)) for r in replies], seen=[])


def test_ticket_rejects_a_generic_title():
    with pytest.raises(ValidationError, match="title is generic"):
        lesson.Ticket.model_validate(GENERIC)


def test_ticket_rejects_an_unknown_priority():
    with pytest.raises(ValidationError):
        lesson.Ticket.model_validate({**GOOD, "priority": "urgent"})


def test_schema_rules_lists_each_field_with_its_description():
    rules = lesson.schema_rules(lesson.Ticket)
    for field in ("title", "priority", "product", "steps"):
        assert f"- {field}: " in rules


def test_extract_returns_the_ticket_with_no_repair_when_the_first_reply_is_valid():
    ticket, repairs = lesson.extract(fake(GOOD), lesson.EMAIL)
    assert ticket.title == "Bill payment hangs"
    assert repairs == 0


def test_extract_sends_the_error_back_and_uses_the_repaired_reply():
    model = fake(GENERIC, GOOD)
    ticket, repairs = lesson.extract(model, lesson.EMAIL)

    assert repairs == 1
    assert ticket.title == "Bill payment hangs"
    repair_request = model.seen[1][-1].content
    assert "title is generic" in repair_request


def test_extract_raises_when_every_attempt_fails():
    with pytest.raises(ValueError, match="no valid Ticket after 2 attempts"):
        lesson.extract(fake(GENERIC, GENERIC), lesson.EMAIL)


def test_extract_without_rules_leaves_the_rules_out_of_the_prompt():
    model = fake(GOOD)
    lesson.extract(model, lesson.EMAIL, rules=False)
    assert "Field rules" not in model.seen[0][0].content
