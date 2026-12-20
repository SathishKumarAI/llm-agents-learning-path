# `lessons/40_release/test_main.py`

## What this file does
It tests the version check of `main.py`, and it reads `release.yml` as data to test its rules:
the trigger, the order of the jobs, the SHA pins, the permissions and the image tags. It does
not run the workflow.

## Why it exists
A workflow runs only on a tag push. A mistake in it shows up on release day, in public. These
tests find the mistake in each pull request, with no tag and no network. Each test takes 0.01 s or less.

## How to think about it
A workflow file is data. Read it with `yaml.safe_load` and test the data, as for any config.
`actionlint` checks that GitHub can run the file. These tests check that it does what this repo
wants. You need both.

## Block by block

### Block 1: the workflow as data

```python
WORKFLOWS = lesson.ROOT / ".github" / "workflows"
RELEASE = yaml.safe_load((WORKFLOWS / "release.yml").read_text(encoding="utf-8"))
SHA_PIN = re.compile(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}")
```

- **What:** loads `release.yml` one time, and the form of a pinned action: `owner/repo@<40 hex>`.
- **Why PyYAML:** it is in `uv.lock` already (a dependency of `langchain-core`), and lesson 18
  uses it. No new package.
- **Why `safe_load`:** it builds only plain data. `yaml.load` can build Python objects.

### Block 2: the allowed permissions

```python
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
```

- **What:** each job and the exact permissions that it may have.
- **Why exact and not "at most":** a new permission must be a choice. A reviewer then sees it in
  this file, not as a silent change in the workflow.

### Block 3: the tag check on a real tag build

```python
@pytest.mark.skipif(os.getenv("GITHUB_REF_TYPE") != "tag", reason="only on a tag build")
def test_the_pushed_tag_matches_the_versions():
    assert lesson.check(os.environ["GITHUB_REF_NAME"]) == []
```

- **What:** on a tag build, GitHub sets `GITHUB_REF_TYPE=tag` and `GITHUB_REF_NAME=v0.1.0`. The
  test checks that tag. On a pull request, it skips.
- **Why in pytest:** `release.yml` calls `ci.yml`, which runs pytest. So a bad tag stops the
  release in the first job, before any image is built.

### Block 4: the trigger

```python
def test_release_runs_only_on_a_version_tag():
    # PyYAML reads the key "on" as the boolean True (YAML 1.1).
    assert RELEASE[True] == {"push": {"tags": ["v*.*.*"]}}
```

- **What:** the only trigger is a push of a `v*.*.*` tag.
- **Trap:** in YAML 1.1, `on` means `true`. So the key is `True`, not `"on"`. `RELEASE["on"]`
  gives `KeyError: 'on'`.

### Block 5: the pins

```python
@pytest.mark.parametrize("workflow", ["release.yml", "ci.yml"])
def test_every_action_is_pinned_to_a_full_commit_sha(workflow):
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    uses = re.findall(r"uses:\s*(\S+)", text)
    assert uses
    loose = [u for u in uses if not u.startswith("./") and not SHA_PIN.fullmatch(u)]
    assert not loose, f"pin to a 40-character SHA: {loose}"
```

- **What:** each `uses:` in both files has a 40-character SHA. A local `./` workflow is the same
  commit, so it needs none.
- **Why the text and not the YAML:** `uses:` sits at two depths (a job and a step). A regular
  expression finds both. `assert uses` stops a pattern that finds nothing from passing.
- **Why `ci.yml` too:** `release.yml` runs `ci.yml`. An unpinned action there runs in the release.

### Block 6: least privilege

```python
def test_each_job_has_least_privilege():
    assert RELEASE["permissions"] == {}
    for name, job in RELEASE["jobs"].items():
        assert job["permissions"] == ALLOWED[name], name
```

- **What:** no default permission, and each job has exactly its list. A new job with no entry in
  `ALLOWED` fails with `KeyError`, so it must be added on purpose.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `KeyError: 'on'` | YAML 1.1 reads `on` as `True` | Use `RELEASE[True]` |
| `test_the_pushed_tag_matches_the_versions` shows `s` | Not a tag build | Expected. Set `GITHUB_REF_TYPE=tag GITHUB_REF_NAME=v0.1.0` to run it |

## Try it

1. Run `GITHUB_REF_TYPE=tag GITHUB_REF_NAME=v0.1.1 uv run pytest lessons/40_release -k pushed`.
   Check: it fails with `pyproject.toml says 0.1.0, the tag says 0.1.1`.
2. Add a job `notify` with `permissions: {contents: write}`. Check:
   `test_each_job_has_least_privilege` fails with `KeyError: 'notify'`.
