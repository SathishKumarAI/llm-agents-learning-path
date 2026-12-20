# `.github/workflows/release.yml`

## What this file does
On a version tag such as `v0.1.0`, it runs the CI checks and builds the api and ui images. It
pushes them to GHCR with a signed provenance, and makes a GitHub Release. It does not choose the version. The
version is in `pyproject.toml`. The steps to cut a release are in `docs/RELEASE.md`.

## Why it exists
A release by hand has many steps, and a person forgets one. The workflow does each step in the same
order each time. It also refuses a tag that does not agree with the version files.

## How to think about it
The simplest release is `docker build` and `docker push` on your laptop. That image has no record
of the commit or the checks that made it. This file adds three things, in order:

1. A gate: the same checks as a pull request. A broken commit gets no image.
2. A record: each image has a tag for the version and a tag for the commit. A signed
   provenance says which workflow built it from which commit.
3. Notes: the GitHub Release text is the CHANGELOG section of that version.

Each job gets only the permissions that it needs. A bad step in one job cannot use the rights of
another job.

## Block by block

### Block 1: when it runs

```yaml
on:
  push:
    tags: ["v*.*.*"]
```

- **What:** a push of a tag like `v0.1.0`. A push to a branch does not start it.
- **Why a glob:** GitHub filters take globs, not regular expressions. `v*.*.*` also matches
  `v1.2.3-rc1`. `lessons/40_release/main.py` then refuses that tag, so no image is pushed.
- **How to think:** what is the one human act that means "ship this"? Here it is a tag push.

### Block 2: no permission by default

```yaml
# No job gets a permission that it does not name below.
permissions: {}
```

- **What:** the default token of each job has no permission.
- **Why:** the repo default can give write access to all jobs. With `{}`, each job must name what
  it needs. `test_each_job_has_least_privilege` checks each job against a fixed list.

### Block 3: the image names

```yaml
env:
  IMAGE_PREFIX: ghcr.io/sathishkumarai/llm-agents-learning-path
```

- **What:** the start of both image names. The jobs add `-api` or `-ui`.
- **Why lowercase:** a registry name must be lowercase. `${{ github.repository }}` has capitals
  (`SathishKumarAI`), so the name is written out.

### Block 4: the checks first

```yaml
checks:
  uses: ./.github/workflows/ci.yml
  permissions:
    contents: read
```

- **What:** runs all of `ci.yml` (ruff, pyright, pytest, the UI checks) as a called workflow.
- **Why a call and not a copy:** one file holds the checks. A copy would drift from `ci.yml`.
- **The version check:** on a tag build `GITHUB_REF_TYPE` is `tag`. Then pytest runs
  `test_the_pushed_tag_matches_the_versions`. A tag that does not match fails here.
- **Why `./`:** a local file has no SHA to pin. It is the same commit as the tag.

### Block 5: one job for each image

```yaml
images:
  needs: checks
  runs-on: ubuntu-latest
  permissions:
    contents: read
    packages: write # push to GHCR
    id-token: write # sign the provenance with Sigstore
    attestations: write # save the provenance on GitHub
  strategy:
    matrix:
      # The Dockerfile paths must match lesson 38 (docker compose).
      include:
        - image: api
          file: docker/api.Dockerfile
        - image: ui
          file: docker/ui.Dockerfile
```

- **What:** after the checks pass, two jobs run at the same time, one for each image.
- **Why these permissions:** `packages: write` pushes the image. `id-token` and `attestations`
  sign and save the provenance. Only this job has them.
- **Trap:** the paths come from lesson 38. If lesson 38 uses other paths, change them here.

### Block 6: the tag values

```yaml
- id: tags
  run: |
    echo "version=${GITHUB_REF_NAME#v}" >> "$GITHUB_OUTPUT"
    echo "short=${GITHUB_SHA::7}" >> "$GITHUB_OUTPUT"
```

- **What:** `v0.1.0` becomes `0.1.0`. The commit SHA becomes its first 7 characters.
- **Why shell and not `docker/metadata-action`:** two lines of shell need no extra action to pin.

### Block 7: log in, build, push

```yaml
- uses: docker/setup-buildx-action@f87e5991a6d7451dcb8d9637bfbc97413f497069 # v4.4.1
- uses: docker/login-action@8aa5831fb8d48d8f76594c7ddde61ae58019f550 # v4.8.0
  with:
    registry: ghcr.io
    username: ${{ github.actor }}
    password: ${{ secrets.GITHUB_TOKEN }}
- id: build
  uses: docker/build-push-action@c3c9e263c25d99ce0380d002d59b67737d91b0dc # v7.4.0
  with:
    context: .
    file: ${{ matrix.file }}
    push: true
    # No "latest": a tag that moves cannot be rolled back to. See docs/RELEASE.md.
    tags: |
      ${{ env.IMAGE_PREFIX }}-${{ matrix.image }}:${{ steps.tags.outputs.version }}
      ${{ env.IMAGE_PREFIX }}-${{ matrix.image }}:sha-${{ steps.tags.outputs.short }}
```

- **What:** builds the image from the repo root with the matrix Dockerfile, and pushes two tags.
- **Why `GITHUB_TOKEN`:** it lasts for one job and needs no secret that you make. No personal
  token is stored in the repo.
- **Why a SHA after `@`:** a tag like `@v7` can move to new code. A commit SHA cannot. The comment
  says the version. `test_every_action_is_pinned_to_a_full_commit_sha` checks each `uses:`.
- **Why no `latest`:** `latest` points to a new image after each release. A compose file with
  `latest` changes when nobody changed it, and you cannot roll back to it.
- **Why context `.`:** the api image needs `src/` and `apps/`. A Dockerfile in `docker/` cannot
  copy files outside its context.

### Block 8: the signed provenance

```yaml
- uses: actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6 # v4.2.2
  with:
    subject-name: ${{ env.IMAGE_PREFIX }}-${{ matrix.image }}
    subject-digest: ${{ steps.build.outputs.digest }}
    push-to-registry: true
    # Storage records are for organization repos only. This repo belongs to a user.
    create-storage-record: false
```

- **What:** signs a SLSA provenance for the image digest with a short Sigstore certificate. It
  saves it on GitHub and in GHCR.
- **Why the digest:** a tag can move. The digest is the hash of the image content.
- **Why `actions/attest`:** `actions/attest-build-provenance` v4 is a wrapper on it.
- **Check it:** `gh attestation verify oci://<image>:<version> --owner SathishKumarAI`. See
  `docs/RELEASE.md`.

### Block 9: the GitHub Release

```yaml
release:
  needs: images
  runs-on: ubuntu-latest
  permissions:
    contents: write # create the GitHub Release
  steps:
    - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
      with:
        persist-credentials: false
    # Fails (exit 1) if the tag, the versions and CHANGELOG.md do not agree.
    - run: python3 lessons/40_release/main.py "$GITHUB_REF_NAME" > notes.md
    - run: gh release create "$GITHUB_REF_NAME" --verify-tag --title "$GITHUB_REF_NAME" --notes-file notes.md
      env:
        GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

- **What:** after both images are pushed, it writes the notes and makes the release.
- **Why `python3` and not `uv run`:** `main.py` uses only the standard library. The runner has
  Python 3.12, so no install step is needed.
- **Why `gh` and not a release action:** `gh` is on the runner. It is one less action to pin.
- **Why `persist-credentials: false`:** the checkout does not leave the token in `.git/config`.
  Only the `gh` step gets it.
- **Why last:** a release page for images that failed to push would point at nothing.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| The `checks` job fails in `test_the_pushed_tag_matches_the_versions` | The tag and `pyproject.toml` disagree | Delete the tag, fix the version, tag again (`docs/RELEASE.md`) |
| The build step cannot find `docker/api.Dockerfile` (not seen yet: no tag was pushed) | Lesson 38 is not merged, or it uses other paths | Merge lesson 38, or change the matrix `file` values |
| The push is denied (not seen yet: no tag was pushed) | The package exists and is not linked to this repo | In the package settings, give this repo write access |
| `release.yml` does not start | The tag does not match `v*.*.*`, for example `0.1.0` | Tag `v0.1.0` |

## Try it

1. Run `docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint:1.7.12 -no-color`. Check:
   exit 0 and no output.
2. Change `permissions: {}` to `permissions: write-all`. Run `uv run pytest lessons/40_release`.
   Check: `test_each_job_has_least_privilege` fails. Undo the change.
3. Change one SHA to `@v4`. Check: `test_every_action_is_pinned_to_a_full_commit_sha` fails.
