"""Every code and config file must have an explainer beside it: `<file name>.md`.

Owns: the rule that no file ships without its explanation.
Does not own: the content or quality of an explainer (a human review checks that).
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Files that need no explainer: docs are already prose; the rest are generated or legal text.
EXEMPT_NAMES = {"uv.lock", "LICENSE"}


def tracked_files() -> list[Path]:
    # --others --exclude-standard: see new files before they are committed, skip ignored ones.
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [ROOT / line for line in out.splitlines() if line]


def files_without_explainer() -> list[str]:
    files = tracked_files()
    # An explainer on disk that git ignores never reaches GitHub, so it must be in git's list.
    visible = {p for p in files if p.exists()}
    missing = []
    for path in files:
        if path.suffix == ".md" or path.name in EXEMPT_NAMES or not path.exists():
            continue
        if path.with_name(path.name + ".md") not in visible:
            missing.append(path.relative_to(ROOT).as_posix())
    return missing


def test_every_file_has_an_explainer_beside_it():
    missing = files_without_explainer()
    assert not missing, "Write <file>.md for: " + ", ".join(missing)
