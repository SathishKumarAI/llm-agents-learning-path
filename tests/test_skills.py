from pathlib import Path

import pytest

from agentkit.skills import discover_skills, make_skill_tools, skills_prompt


def skill(folder: Path, name: str, description: str, body: str = "Do the thing.") -> None:
    (folder / name).mkdir(parents=True)
    (folder / name / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n{body}\n", encoding="utf-8"
    )


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    skill(tmp_path, "alpha", "Use for alpha jobs.", "# Alpha\n\nStep 1.")
    skill(tmp_path, "beta", "Use for beta jobs.")
    (tmp_path / "alpha" / "notes.md").write_text("extra notes", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("not part of any skill", encoding="utf-8")
    return tmp_path


@pytest.fixture
def tools(folder: Path) -> dict:
    return {t.name: t for t in make_skill_tools(discover_skills(folder))}


def test_discover_skills_reads_name_and_description_from_each_skill_md(folder):
    found = [(s.name, s.description) for s in discover_skills(folder)]
    assert found == [("alpha", "Use for alpha jobs."), ("beta", "Use for beta jobs.")]


def test_a_skill_without_front_matter_is_refused(tmp_path):
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "SKILL.md").write_text("# no front matter", encoding="utf-8")
    with pytest.raises(ValueError, match="bad/SKILL.md: needs front matter"):
        discover_skills(tmp_path)


def test_a_skill_whose_name_does_not_match_its_folder_is_refused(tmp_path):
    skill(tmp_path, "gamma", "x")
    text = (tmp_path / "gamma" / "SKILL.md").read_text(encoding="utf-8")
    (tmp_path / "gamma" / "SKILL.md").write_text(text.replace("name: gamma", "name: other"))
    with pytest.raises(ValueError, match="name 'other' does not match the folder 'gamma'"):
        discover_skills(tmp_path)


def test_the_prompt_lists_names_and_descriptions_but_not_the_bodies(folder):
    prompt = skills_prompt(discover_skills(folder))
    assert "- alpha: Use for alpha jobs." in prompt
    assert "Step 1." not in prompt


def test_load_skill_returns_the_body_and_the_skill_files(tools):
    out = tools["load_skill"].invoke({"name": "alpha"})
    assert out.startswith("# Alpha\n\nStep 1.")
    assert "notes.md" in out


def test_load_skill_names_the_known_skills_when_the_name_is_wrong(tools):
    with pytest.raises(KeyError, match="alpha, beta"):
        tools["load_skill"].invoke({"name": "gamma"})


def test_read_skill_file_reads_a_file_of_the_skill(tools):
    assert tools["read_skill_file"].invoke({"name": "alpha", "path": "notes.md"}) == "extra notes"


@pytest.mark.parametrize("path", ["../secret.txt", "../beta/SKILL.md", "/etc/passwd"])
def test_read_skill_file_stays_inside_the_skill_folder(tools, path):
    with pytest.raises(PermissionError):
        tools["read_skill_file"].invoke({"name": "alpha", "path": path})
