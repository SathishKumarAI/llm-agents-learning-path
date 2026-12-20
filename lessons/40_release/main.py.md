# `lessons/40_release/main.py`

## What this file does
It checks a release tag against the version files and `CHANGELOG.md`. If they agree, it prints
the CHANGELOG notes of that version. It does not build or push images. `release.yml` does that.

## Why it exists
A release has the version in three places: the tag, `pyproject.toml` and
`apps/web/ui/package.json`. If one is wrong, the image says `0.2.0` and the code says `0.1.0`.
Nobody sees it until a bug report names the wrong version. This file stops the release first.

## How to think about it
One source of truth: `pyproject.toml`. The other two must copy it. The simplest check is one
line: `assert tag == "v" + version`. The real file adds three things. It reads the UI version
too. It gives all the problems at once, not only the first. It refuses a tag that is not plain
`vMAJOR.MINOR.PATCH`.

The same file makes the release notes. Then the check and the notes read `CHANGELOG.md` with the
same rule, and cannot disagree.

## Block by block

### Block 1: the root and the tag rule

```python
ROOT = Path(__file__).resolve().parents[2]
TAG = re.compile(r"v(\d+\.\d+\.\d+)")
```

- **What:** the repo root, and the form of a release tag.
- **Why not in `agentkit/config.py`:** the release job runs this file with the runner's
  `python3`, before any install. `agentkit` needs `python-dotenv`, which is not there yet.
- **Why `fullmatch` later:** `v1.2.3-rc1` matches the workflow glob `v*.*.*`. `fullmatch`
  refuses it.

### Block 2: the versions

```python
def versions(root: Path = ROOT) -> dict[str, str]:
    """The version that each file says. pyproject.toml is the one source of truth."""
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    package = json.loads((root / "apps/web/ui/package.json").read_text(encoding="utf-8"))
    return {"pyproject.toml": pyproject["project"]["version"], "package.json": package["version"]}
```

- **What:** reads each version with a real parser.
- **Why `tomllib`:** it is in the standard library since Python 3.11. A regular expression on
  `version = ` would also match a line in another table.
- **How to think:** the file name is the key, so an error message can name the file to fix.

### Block 3: one CHANGELOG section

```python
def changelog_section(text: str, version: str) -> str | None:
    """The body of `## [version] ...` up to the next `## [`, or None if there is none."""
    match = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.M | re.S)
    return match.group(1).strip() if match else None
```

- **What:** finds the heading `## [0.1.0] - 2026-12-19` and takes the text to the next `## [`.
- **Why `re.escape`:** in a pattern, `.` is any character. Without it, `1x2.0` would find the
  section `1.2.0`. A test checks this.
- **Why `## [` as the end:** Keep a Changelog starts each version with `## [`. A `###` heading
  inside the section does not end it.

### Block 4: all the problems

```python
def check(tag: str, root: Path = ROOT) -> list[str]:
    """All the problems with this tag. An empty list means: release it."""
    match = TAG.fullmatch(tag)
    if not match:
        return [f"tag {tag!r} is not vMAJOR.MINOR.PATCH"]
    version = match.group(1)
    errors = [
        f"{name} says {found}, the tag says {version}"
        for name, found in versions(root).items()
        if found != version
    ]
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    if not changelog_section(changelog, version):
        errors.append(f"CHANGELOG.md has no '## [{version}]' section, or it is empty")
    return errors
```

- **What:** returns a list of messages. An empty list means the tag is good.
- **Why a list and not an exception:** you see all three problems in one run, and fix them in
  one commit.
- **Why an empty section fails:** a release with empty notes tells a user nothing.

### Block 5: the command

```python
def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: main.py vMAJOR.MINOR.PATCH", file=sys.stderr)
        return 2
    errors = check(argv[1])
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if errors:
        return 1
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    # Bytes, not print: a piped Windows stdout is cp1252 and fails on some characters.
    sys.stdout.buffer.write(f"{changelog_section(changelog, argv[1][1:])}\n".encode())
    return 0
```

- **What:** errors go to stderr with exit 1. The notes go to stdout with exit 0.
- **Why the split:** the workflow writes stdout to `notes.md`. An error message must not end up in
  the release notes.
- **Why bytes:** on Windows, a pipe uses cp1252. A note with a character outside it would crash
  `print`.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `error: package.json says 0.1.0, the tag says 0.2.0` | You changed `pyproject.toml` only | Set the same version in `apps/web/ui/package.json` |
| `error: CHANGELOG.md has no '## [0.2.0]' section, or it is empty` | The notes are still under `## [Unreleased]` | Rename that heading to `## [0.2.0] - <date>` |
| `error: tag '0.2.0' is not vMAJOR.MINOR.PATCH` | The tag has no `v` | Use `v0.2.0` |

## Try it

1. Run `uv run python lessons/40_release/main.py v0.1.0`. Check: the 0.1.0 notes print.
2. Run `uv run python lessons/40_release/main.py v0.2.0; echo $?`. Check: three `error:` lines,
   then `1`.
