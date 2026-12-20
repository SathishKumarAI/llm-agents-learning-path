import asyncio

import agent_cli.commands as commands
from agent_cli.app import AgentApp
from agent_cli.widgets import AssistantMessage, UserMessage
from agentkit.agent import build_agent
from agentkit.testing import fake_model


def make_app(tmp_path, replies, models=None):
    """An app with a scripted model and sessions in tmp_path, built the way main() builds it."""
    model = fake_model(*replies)
    seen_models = [] if models is None else models

    def factory(name, saver, ext=None):
        seen_models.append(name)
        return build_agent(model, [], checkpointer=saver)

    return AgentApp(None, "ollama:fake", factory=factory, sessions_path=tmp_path / "s.sqlite")


def drive(app, *lines, history=None):
    """Type each line. If history is a list, the thread's messages are put in it at the end
    (while the app runs: the SQLite connection closes with the app)."""

    async def go():
        async with app.run_test() as pilot:
            for line in lines:
                await pilot.click("#prompt")
                await pilot.press(*line, "enter")
                await app.workers.wait_for_complete()
                await pilot.pause()
            if history is not None:
                history.extend(await app.history())
            return (
                [str(w.render()) for w in app.query(".notice, .error")],
                [str(w.render()) for w in app.query(UserMessage)],
                [w.source for w in app.query(AssistantMessage)],
            )

    return asyncio.run(go())


def test_help_lists_every_command(tmp_path):
    (notes, _, _) = drive(make_app(tmp_path, []), "/help")
    for name in commands.COMMANDS:
        assert f"/{name}" in notes[0]


def test_an_unknown_command_says_so(tmp_path):
    (notes, _, _) = drive(make_app(tmp_path, []), "/nope")
    assert notes == ["Unknown command /nope. /help lists them."]


def test_cost_counts_tokens_and_local_models_cost_nothing(tmp_path):
    (notes, _, _) = drive(make_app(tmp_path, ["Hi."]), "hello", "/cost")
    assert notes[-1].startswith("This session:") and notes[-1].endswith("Cost: $0.0000")
    assert "no price" in commands.price("anthropic:claude-x", 10, 10)  # never a guessed price


def test_model_switches_and_keeps_the_conversation(tmp_path):
    models: list[str] = []
    app = make_app(tmp_path, ["Hi, Ada.", "You are Ada."], models)
    notes, _, replies = drive(app, "I am Ada.", "/model ollama:other", "Who am I?")
    assert models == ["ollama:fake", "ollama:other"]
    assert app.model_name == "ollama:other" and replies == ["Hi, Ada.", "You are Ada."]


def test_clear_then_resume_brings_the_old_conversation_back_after_a_restart(tmp_path):
    drive(make_app(tmp_path, ["Hi, Ada."]), "I am Ada.", "/clear")
    # New starts of the app, on the same SQLite file.
    notes, _, _ = drive(make_app(tmp_path, []), "/resume")
    assert "1. I am Ada." in notes[0]
    _, users, replies = drive(make_app(tmp_path, []), "/resume 1")  # it clears the log, then draws
    assert users == ["> I am Ada."] and replies == ["Hi, Ada."]


def test_compact_replaces_old_turns_with_a_summary_and_keeps_the_last_turn(tmp_path, monkeypatch):
    summary_model = fake_model("- The person is Ada.")
    monkeypatch.setattr(commands, "get_model", lambda *a, **k: summary_model)
    app = make_app(tmp_path, ["Hi, Ada.", "Noted: blue.", "Blue, Ada."])
    messages: list = []
    notes, _, _ = drive(app, "I am Ada.", "I like blue.", "/compact", "Recap?", history=messages)
    assert notes[-1].startswith("Compacted 2 messages")  # turn 1: question and answer
    assert "The person is Ada." in str(messages[0].content)
    # The kept turn, then a new turn that works after the compaction.
    assert [str(m.content) for m in messages[-4:]] == [
        "I like blue.",
        "Noted: blue.",
        "Recap?",
        "Blue, Ada.",
    ]
    # Found live: /resume took the summary as the conversation's title.
    notes, _, _ = drive(make_app(tmp_path, []), "/resume")
    assert "1. I like blue." in notes[0]
