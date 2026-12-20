import importlib.util
import os
import re
from pathlib import Path

import pytest
import yaml

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson40_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)

WORKFLOWS = lesson.ROOT / ".github" / "workflows"
RELEASE = yaml.safe_load((WORKFLOWS / "release.yml").read_text(encoding="utf-8"))
SHA_PIN = re.compile(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}")
# Each job may have these permissions and no more. Only "images" may write packages.
ALLOWED = {
    "checks": {"contents": "read"},
    "images": {
        "contents": "read",
        "packages": "write",
        "id-token": "write",
        "attestations": "write",
    },
    "release": {"contents": "write"},
}


def make_repo(tmp_path: Path, py: str, ui: str, changelog: str) -> Path:
    (tmp_path / "apps/web/ui").mkdir(parents=True)
    (tmp_path / "pyproject.toml").write_text(f'[project]\nversion = "{py}"\n', encoding="utf-8")
    (tmp_path / "apps/web/ui/package.json").write_text(f'{{"version": "{ui}"}}', encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    return tmp_path


CHANGELOG = (
    "# Changelog\n\n## [Unreleased]\n\n## [1.2.0] - 2026-12-19\n\n- New.\n\n## [1.1.0]\n\n- Old.\n"
)


def test_the_versions_and_changelog_of_this_repo_agree():
    found = lesson.versions()
    assert found["pyproject.toml"] == found["package.json"], found
    assert lesson.check("v" + found["pyproject.toml"]) == []


@pytest.mark.skipif(os.getenv("GITHUB_REF_TYPE") != "tag", reason="only on a tag build")
def test_the_pushed_tag_matches_the_versions():
    assert lesson.check(os.environ["GITHUB_REF_NAME"]) == []


def test_a_tag_that_differs_from_pyproject_is_refused(tmp_path):
    repo = make_repo(tmp_path, "1.2.0", "1.2.0", CHANGELOG)
    assert lesson.check("v1.2.0", repo) == []
    assert lesson.check("v1.3.0", repo) == [
        "pyproject.toml says 1.2.0, the tag says 1.3.0",
        "package.json says 1.2.0, the tag says 1.3.0",
        "CHANGELOG.md has no '## [1.3.0]' section, or it is empty",
    ]


def test_a_ui_version_left_behind_is_refused(tmp_path):
    repo = make_repo(tmp_path, "1.2.0", "1.1.0", CHANGELOG)
    assert lesson.check("v1.2.0", repo) == ["package.json says 1.1.0, the tag says 1.2.0"]


def test_a_tag_that_is_not_plain_semver_is_refused(tmp_path):
    repo = make_repo(tmp_path, "1.2.0", "1.2.0", CHANGELOG)
    for tag in ("1.2.0", "v1.2", "v1.2.0-rc1"):
        assert lesson.check(tag, repo) == [f"tag {tag!r} is not vMAJOR.MINOR.PATCH"]


def test_the_notes_are_only_the_section_of_that_version():
    assert lesson.changelog_section(CHANGELOG, "1.2.0") == "- New."
    assert lesson.changelog_section(CHANGELOG, "1.1.0") == "- Old."
    assert lesson.changelog_section(CHANGELOG, "1.0.0") is None
    # A dot in the version is a dot, not "any character".
    assert lesson.changelog_section(CHANGELOG, "1x2.0") is None


def test_release_runs_only_on_a_version_tag():
    # PyYAML reads the key "on" as the boolean True (YAML 1.1).
    assert RELEASE[True] == {"push": {"tags": ["v*.*.*"]}}


def test_release_runs_the_ci_checks_before_it_pushes():
    jobs = RELEASE["jobs"]
    assert jobs["checks"]["uses"] == "./.github/workflows/ci.yml"
    assert jobs["images"]["needs"] == "checks"
    assert jobs["release"]["needs"] == "images"
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text(encoding="utf-8"))
    assert "workflow_call" in ci[True]


@pytest.mark.parametrize("workflow", ["release.yml", "ci.yml"])
def test_every_action_is_pinned_to_a_full_commit_sha(workflow):
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    uses = re.findall(r"uses:\s*(\S+)", text)
    assert uses
    loose = [u for u in uses if not u.startswith("./") and not SHA_PIN.fullmatch(u)]
    assert not loose, f"pin to a 40-character SHA: {loose}"


def test_each_job_has_least_privilege():
    assert RELEASE["permissions"] == {}
    for name, job in RELEASE["jobs"].items():
        assert job["permissions"] == ALLOWED[name], name


def test_images_get_the_version_and_sha_tags_and_no_latest():
    steps = RELEASE["jobs"]["images"]["steps"]
    build = next(s for s in steps if s.get("id") == "build")
    tags = build["with"]["tags"].splitlines()
    assert [t.rsplit(":", 1)[1] for t in tags] == [
        "${{ steps.tags.outputs.version }}",
        "sha-${{ steps.tags.outputs.short }}",
    ]
    assert "latest" not in build["with"]["tags"]
