"""Skills: folders with a SKILL.md that the agent loads only when a task needs them.

Owns: finding skills, the short list for the system prompt, and the load_skill and
read_skill_file tools.
Does not own: running a skill's scripts (a skill's text tells the agent which tools to use).
"""

from dataclasses import dataclass
from pathlib import Path

import yaml
from langchain_core.tools import BaseTool, tool

from agentkit.tools.files import resolve_inside


@dataclass(frozen=True)
class Skill:
    name: str
    description: str  # the only text the model sees before it loads the skill
    folder: Path

    def body(self) -> str:
        """SKILL.md without its front matter."""
        return (self.folder / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2].strip()


def discover_skills(folder: Path) -> list[Skill]:
    """Each <folder>/<name>/SKILL.md with front matter `name` and `description`."""
    skills = []
    for path in sorted(folder.glob("*/SKILL.md")):
        where = f"{path.parent.name}/SKILL.md"
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n") or text.count("---") < 2:
            raise ValueError(f"{where}: needs front matter between two --- lines")
        meta = yaml.safe_load(text.split("---", 2)[1]) or {}
        if meta.get("name") != path.parent.name:
            raise ValueError(
                f"{where}: name {meta.get('name')!r} does not match the folder {path.parent.name!r}"
            )
        skills.append(Skill(meta["name"], str(meta.get("description", "")).strip(), path.parent))
    return skills


def skills_prompt(skills: list[Skill]) -> str:
    """The text for the system prompt: one line for each skill. The bodies are not included."""
    lines = "\n".join(f"- {s.name}: {s.description}" for s in skills)
    return f"Skills you can load with load_skill when a task matches the description:\n{lines}"


def make_skill_tools(skills: list[Skill]) -> list[BaseTool]:
    by_name = {s.name: s for s in skills}

    def find(name: str) -> Skill:
        if name not in by_name:
            raise KeyError(f"no skill {name!r}; skills: {', '.join(by_name)}")
        return by_name[name]

    @tool
    def load_skill(name: str) -> str:
        """Load the full instructions of a skill, and the names of its extra files."""
        skill = find(name)
        files = sorted(p.name for p in skill.folder.iterdir() if p.name != "SKILL.md")
        extra = f"\n\nFiles in this skill: {', '.join(files)}" if files else ""
        return skill.body() + extra

    @tool
    def read_skill_file(name: str, path: str) -> str:
        """Read one extra file of a skill, like examples.md."""
        return resolve_inside(find(name).folder, path).read_text(encoding="utf-8")

    return [load_skill, read_skill_file]
