from agent_cli.context import project_prompt
from agentkit import config


def test_no_agents_md_adds_nothing(tmp_path):
    assert project_prompt(tmp_path) == ""


def test_agents_md_is_added_inside_tags(tmp_path):
    (tmp_path / "AGENTS.md").write_text("Use tabs. Run uv run pytest.", encoding="utf-8")
    text = project_prompt(tmp_path)
    assert "<project_instructions>\nUse tabs. Run uv run pytest.\n</project_instructions>" in text


def test_a_huge_agents_md_is_cut_and_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PROJECT_PROMPT_MAX_CHARS", 10)
    (tmp_path / "AGENTS.md").write_text("x" * 50, encoding="utf-8")
    text = project_prompt(tmp_path)
    assert "x" * 10 + "\n... (AGENTS.md cut at 10 characters)" in text and "x" * 11 not in text
