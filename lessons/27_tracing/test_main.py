import importlib.util
from pathlib import Path
from types import SimpleNamespace

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson27_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def span(span_id, parent, name, kind, start, end):
    return SimpleNamespace(
        span_id=span_id, parent_id=parent, name=name, span_type=kind,
        start_time_ns=start * 1_000_000, end_time_ns=end * 1_000_000,
    )  # fmt: skip


def test_the_tree_shows_models_and_tools_and_hides_middleware(capsys):
    spans = [
        span("a", None, "LangGraph", "CHAIN", 0, 100),
        span("b", "a", "ModelCallLimitMiddleware.before_model", "CHAIN", 0, 1),
        span("c", "a", "ChatOllama", "CHAT_MODEL", 1, 60),
        span("d", "a", "calculator", "TOOL", 60, 61),
    ]
    lesson.print_tree(SimpleNamespace(data=SimpleNamespace(spans=spans)))
    out = capsys.readouterr().out
    assert "LangGraph [CHAIN] 100 ms" in out
    assert "ChatOllama [CHAT_MODEL] 59 ms" in out and "calculator [TOOL]" in out
    assert "Middleware" not in out
