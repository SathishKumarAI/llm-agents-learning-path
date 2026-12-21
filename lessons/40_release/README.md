# Lesson 40: release: images to GHCR on a tag

## Goal

At the end of this lesson, you can:

1. Keep one version in `pyproject.toml`, and stop a release when another file disagrees.
2. Write a CHANGELOG in the Keep a Changelog format, and use one section as the release notes.
3. Push the api and ui images to GHCR on a `v*.*.*` tag, after the same checks as CI.
4. Pin each action to a commit SHA, and give each job only the permissions that it needs.
5. Check an image by its digest and by its signed provenance.

## Concept

A release is a tag. The tag starts a workflow with three jobs in a line. Each job starts only
when the job before it passed.

```mermaid
flowchart LR
  T["git push origin v0.1.0"] --> C["checks<br/>ci.yml: ruff, pyright, pytest, UI<br/>+ tag = versions"]
  C --> I["images (api, ui)<br/>build, push to GHCR<br/>tags 0.1.0 and sha-abc1234<br/>signed provenance"]
  I --> R["release<br/>notes from CHANGELOG.md<br/>gh release create"]
  C -. fails .-> X["no image, no release"]
```

| Idea | In this repo |
|---|---|
| One source of truth for the version | `pyproject.toml` `version`. `apps/web/ui/package.json` copies it |
| A tag that agrees, or no release | `lessons/40_release/main.py` `check()`, run by pytest in the `checks` job |
| Tags that do not move | `0.1.0` and `sha-<7>`. No `latest` |
| Least privilege | `permissions: {}` at the top. Only `images` can write packages |
| Supply chain | Each action pinned to a 40-character SHA. Provenance signed with Sigstore |

## Code walk

| File | What it does |
|---|---|
| `.github/workflows/release.yml` | The tag trigger, the three jobs, the pins and the permissions |
| `.github/workflows/ci.yml` | Now also `workflow_call`, so the release runs it. Its actions are now pinned to SHAs |
| `lessons/40_release/main.py` | `versions()`, `changelog_section()`, `check()`. Standard library only |
| `lessons/40_release/test_main.py` | The version check, and `release.yml` read as data |
| `CHANGELOG.md` | The `0.1.0` notes: lessons 01 to 32, 34, 35 and this one, from `docs/WORKLOG.md` |
| `docs/RELEASE.md` | How to cut a release, roll back and verify an image |

Each code file has a `<file>.md` explainer beside it.

## Run it

```bash
uv run python lessons/40_release/main.py v0.1.0
uv run python lessons/40_release/main.py v0.2.0; echo "exit=$?"
uv run pytest lessons/40_release
```

Output on 2026-12-19, Windows 11. The first command printed the `0.1.0` section of
`CHANGELOG.md`. The second command:

```text
error: pyproject.toml says 0.1.0, the tag says 0.2.0
error: package.json says 0.1.0, the tag says 0.2.0
error: CHANGELOG.md has no '## [0.2.0]' section, or it is empty
exit=1
```

pytest: 11 passed, 1 skipped. The skipped test runs only on a tag build. Run it as a tag build:

```bash
GITHUB_REF_TYPE=tag GITHUB_REF_NAME=v0.1.1 uv run pytest lessons/40_release -k pushed
```

It failed with `'pyproject.toml says 0.1.0, the tag says 0.1.1'`. With `v0.1.0`, it passed.

Lint the workflows with actionlint 1.7.12 (it runs shellcheck on each `run:` too):

```bash
docker run --rm -v "$PWD:/repo" -w /repo \
  rhysd/actionlint:1.7.12@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667 \
  -no-color -verbose
```

Result: `Found 0 errors in 2 files`, exit 0. A test file with `echo $FOO > $GITHUB_OUTPUT` gave
`SC2086:info:1:13: Double quote to prevent globbing and word splitting`, exit 1.

Live release: not run yet (2026-12-21). No tag was pushed. The images that the workflow pushes
ran in the live batch of lesson 38.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `invalid boolean value "never" for -color: parse error` | actionlint has `-color` (on) and `-no-color`, not `-color=never` | Use `-no-color` |
| A pin from `gh api repos/astral-sh/setup-uv/git/ref/tags/v6` is `d0d8abe...`, the wrong SHA | `v6` is an annotated tag. The ref points to the tag object, not to the commit | Read `.object.type`. If it is `tag`, run `gh api repos/<owner>/<repo>/git/tags/<sha>` and use its `.object.sha` |
| `KeyError: 'on'` in a test that reads a workflow | YAML 1.1 reads the key `on` as the boolean `True` | Use `workflow[True]` |
| `test_the_pushed_tag_matches_the_versions` fails in the release | The tag and `pyproject.toml` disagree | Delete the tag. Fix the version on a branch. Tag again |
| The `images` job cannot find `docker/api.Dockerfile` (not seen: no tag was pushed) | Lesson 38 is not merged, or it uses other paths | Merge lesson 38, or change the matrix `file` values |

## Exercises

1. Make a release candidate tag `v0.2.0-rc1` pass. Change `TAG` in `main.py` and the test of
   plain semver. Check: `check("v0.2.0-rc1", repo)` returns `[]` when the files say `0.2.0-rc1`.
2. Add an SBOM to each image: `sbom: true` on `docker/build-push-action`. Check: actionlint exit 0,
   and `docker buildx imagetools inspect <image> --format '{{json .SBOM}}'` shows packages after a
   release.
3. Add `uv.lock` to `versions()`: the `agentkit` package has a version there too. Check: a test
   with a lock file that says `0.0.9` fails with `uv.lock says 0.0.9`.
