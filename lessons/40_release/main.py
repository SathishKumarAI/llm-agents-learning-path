"""Check a release tag against the version files, then print its CHANGELOG notes.

Owns: the rule "tag = pyproject version = package.json version = a CHANGELOG section".
Does not own: the build or the push of images (`.github/workflows/release.yml` does that).

Run: python lessons/40_release/main.py v0.1.0 > notes.md
Standard library only: the release job runs it with the runner's python3, before any install.
"""

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TAG = re.compile(r"v(\d+\.\d+\.\d+)")


def versions(root: Path = ROOT) -> dict[str, str]:
    """The version that each file says. pyproject.toml is the one source of truth."""
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    package = json.loads((root / "apps/web/ui/package.json").read_text(encoding="utf-8"))
    return {"pyproject.toml": pyproject["project"]["version"], "package.json": package["version"]}


def changelog_section(text: str, version: str) -> str | None:
    """The body of `## [version] ...` up to the next `## [`, or None if there is none."""
    match = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.M | re.S)
    return match.group(1).strip() if match else None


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


if __name__ == "__main__":
    sys.exit(main(sys.argv))
