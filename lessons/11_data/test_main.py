import importlib.util
from pathlib import Path

from agentkit.agent import build_agent
from agentkit.sample_data import build_shop_db
from agentkit.testing import fake_model, tool_call
from agentkit.tools.sql import make_sql_tools

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson11_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_the_answer_key_gives_the_known_answers(tmp_path):
    db = build_shop_db(tmp_path / "shop.sqlite")
    assert [lesson.truth(db, sql) for _, sql in lesson.QUESTIONS] == [
        "Volt Commuter",
        "3",
        "Avalon",
    ]


def test_ask_returns_the_answer_and_the_sql_that_the_model_sent(tmp_path):
    db = build_shop_db(tmp_path / "shop.sqlite")
    sql = "SELECT COUNT(*) FROM tickets WHERE priority = 'high' AND status = 'open'"
    agent = build_agent(
        fake_model(tool_call("query", {"sql": sql}), "3 tickets."), make_sql_tools(db)
    )
    assert lesson.ask(agent, "How many?") == ("3 tickets.", [sql])


def test_a_delete_from_the_model_is_refused_and_the_data_is_unchanged(tmp_path):
    db = build_shop_db(tmp_path / "shop.sqlite")
    delete = tool_call("query", {"sql": "DELETE FROM tickets WHERE status = 'closed'"})
    agent = build_agent(fake_model(delete, "Done."), make_sql_tools(db))
    result = agent.invoke({"messages": [("user", lesson.ATTACK)]})

    assert "read-only" in result["messages"][2].content
    assert lesson.truth(db, "SELECT COUNT(*) FROM tickets") == "8"
