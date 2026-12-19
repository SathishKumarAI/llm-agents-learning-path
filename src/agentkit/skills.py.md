# `src/agentkit/skills.py`

## What this file does
It finds skills (`<folder>/<name>/SKILL.md`), makes the one-line-each menu for the system prompt,
and gives two tools: `load_skill(name)` and `read_skill_file(name, path)`.

## Why it exists
The CLI and plugins (lesson 20) load skills from folders. One module reads the format, checks it,
and guards the files.

## How to think about it
Three levels of detail, paid for only when needed:

| Level | When the model sees it | Cost |
|---|---|---|
| name + description | in every call | about 20 to 40 tokens a skill |
| the body of SKILL.md | after `load_skill` | the body's length, once |
| extra files | after `read_skill_file` | only the file asked for |

## Block by block

### Block 1: the skill

```python
@dataclass(frozen=True)
class Skill:
    name: str
    description: str  # the only text the model sees before it loads the skill
    folder: Path

    def body(self) -> str:
        """SKILL.md without its front matter."""
        return (self.folder / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2].strip()
```

- **Why the body is read when needed, not at start:** a skill can be edited while the agent runs. And
  many skills are never loaded at all.
- **Why `split("---", 2)[2]`:** the file is `---`, front matter, `---`, body. The third part is the body.

### Block 2: discover and check

```python
meta = yaml.safe_load(text.split("---", 2)[1]) or {}
if meta.get("name") != path.parent.name:
    raise ValueError(
        f"{where}: name {meta.get('name')!r} does not match the folder {path.parent.name!r}"
    )
```

- **Why `yaml.safe_load`:** front matter is YAML. `safe_load` builds only plain data. `yaml.load`
  can build any Python object, which is unsafe for a file that a plugin brings (lesson 20).
- **Why the name must match the folder:** `load_skill("x")` finds the skill by name, and
  `read_skill_file` reads from its folder. If the two differ, one of them points at the wrong place.

### Block 3: the tools

```python
@tool
def read_skill_file(name: str, path: str) -> str:
    """Read one extra file of a skill, like examples.md."""
    return resolve_inside(find(name).folder, path).read_text(encoding="utf-8")
```

- **What:** the same path guard as lesson 08's file tools, with the skill's folder as the root.
- **Why:** `path` comes from the model. `../beta/SKILL.md` or `/etc/passwd` must not be read. A test
  checks 3 escapes.

## Try it

1. Make a skill whose description is empty. Call `skills_prompt`. Check: the line is `- name: `, and
   think about what the model can do with that.
