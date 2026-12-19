# `tests/test_skills.py`

## What this file does
It tests the skills module with skills made in a temp folder: discovery, two bad files, the menu
text, `load_skill`, and `read_skill_file` with its guard.

## Why it exists
Skills come from files that people write by hand, and from plugins that other people write. The
loader must refuse a bad file with a clear message, and must never read outside a skill.

## Block by block

### Block 1: the menu has no bodies

```python
prompt = skills_prompt(discover_skills(folder))
assert "- alpha: Use for alpha jobs." in prompt
assert "Step 1." not in prompt
```

- **What:** the body text is not in the menu. That is the whole point of loading on demand.

### Block 2: the guard

```python
@pytest.mark.parametrize("path", ["../secret.txt", "../beta/SKILL.md", "/etc/passwd"])
def test_read_skill_file_stays_inside_the_skill_folder(tools, path):
    with pytest.raises(PermissionError):
        tools["read_skill_file"].invoke({"name": "alpha", "path": path})
```

- **What:** a file next to the skills, another skill's file, and a system file. All refused.
- **Why `PermissionError`:** `OutsideRootError` is a `PermissionError` (lesson 08).

## Try it

1. Add a case `"notes.md/../../secret.txt"`. Check: it is refused.
