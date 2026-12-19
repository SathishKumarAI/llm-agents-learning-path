from pathlib import Path

from agentkit.agent import build_agent
from agentkit.memory import compaction, open_checkpointer, thread_ids
from agentkit.testing import fake_model


def say(agent, thread: str, text: str) -> None:
    agent.invoke({"messages": [("user", text)]}, {"configurable": {"thread_id": thread}})


def test_a_new_checkpointer_on_the_same_file_restores_the_thread(tmp_path: Path):
    db = tmp_path / "memory.sqlite"
    say(
        build_agent(fake_model("Hello Ada."), [], checkpointer=open_checkpointer(db)),
        "A",
        "I am Ada.",
    )

    later = fake_model("You are Ada.")  # as if the program had stopped and started again
    say(build_agent(later, [], checkpointer=open_checkpointer(db)), "A", "Who am I?")
    assert [m.content for m in later.calls[0]] == ["I am Ada.", "Hello Ada.", "Who am I?"]


def test_threads_do_not_see_each_other(tmp_path: Path):
    model = fake_model("ok", "ok")
    agent = build_agent(model, [], checkpointer=open_checkpointer(tmp_path / "m.sqlite"))
    say(agent, "A", "secret for A")
    say(agent, "B", "hello")
    assert [m.content for m in model.calls[1]] == ["hello"]


def test_thread_ids_lists_each_thread_once(tmp_path: Path):
    saver = open_checkpointer(tmp_path / "m.sqlite")
    agent = build_agent(fake_model(*["ok"] * 3), [], checkpointer=saver)
    for thread in ("A", "B", "A"):
        say(agent, thread, "hi")
    assert sorted(thread_ids(saver)) == ["A", "B"]


def test_open_checkpointer_makes_the_folder(tmp_path: Path):
    open_checkpointer(tmp_path / "new" / "dir" / "m.sqlite")
    assert (tmp_path / "new" / "dir" / "m.sqlite").exists()


def test_compaction_replaces_old_turns_with_a_summary(tmp_path: Path):
    summarizer = fake_model("SUMMARY: the user is Ada.")
    model = fake_model(*["ok"] * 10)
    agent = build_agent(
        model,
        [],
        middleware=[compaction(summarizer, trigger=("messages", 6), keep=2)],
        checkpointer=open_checkpointer(tmp_path / "m.sqlite"),
    )
    for i in range(5):
        say(agent, "A", f"turn {i}")

    assert len(summarizer.calls) == 1
    last_input = model.calls[-1]
    assert "SUMMARY: the user is Ada." in last_input[0].content
    assert last_input[-1].content == "turn 4"
    assert all("turn 0" not in str(m.content) for m in last_input)
