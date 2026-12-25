# Release

A release is a `vMAJOR.MINOR.PATCH` tag on `main`. The tag starts
`.github/workflows/release.yml`. The workflow runs the CI checks, pushes two images to GHCR and
makes a GitHub Release with the CHANGELOG notes.

| Image | Tags |
|---|---|
| `ghcr.io/sathishkumarai/llm-agents-learning-path-api` | `<version>`, `sha-<7 characters of the commit>` |
| `ghcr.io/sathishkumarai/llm-agents-learning-path-ui` | `<version>`, `sha-<7 characters of the commit>` |

There is no `latest` tag. A `latest` tag moves to a new image on each release. A deploy that
uses it changes when nobody changed the deploy, and you cannot roll back to "the old latest".

Live release: `v0.1.0` on 2026-12-24, on commit `73dd817`. The release run passed all 5 jobs. Both
images can be pulled with no login (public). The `0.1.0` and `sha-73dd817` tags give the same
digest, and `gh attestation verify` with `--signer-workflow` exits 0 for both images:

| Image | Digest |
|---|---|
| `...-api:0.1.0` | `sha256:fd7a5e63d931847698e6afcbb7f3beacaf4e1751ac34206681b2930ff4c5ca38` |
| `...-ui:0.1.0` | `sha256:c819ece6f82fd2dfbb24a14fa773063b2f8af814b58ed7619ec7d6cb265d834e` |

Push a tag only when the owner says so.

## Cut a release

The version has one source of truth: `version` in `pyproject.toml`. Two files copy it.
`lessons/40_release/main.py` refuses a tag when one of them disagrees.

1. Start from an up-to-date `main`, on a new branch:

   ```bash
   git switch main && git pull
   git switch -c chore/release-0.2.0
   ```

2. Choose the new version. Bug fixes only: PATCH (`0.1.1`). New features: MINOR (`0.2.0`). A
   change that breaks a user: MAJOR. Before `1.0.0`, MINOR can also break.
3. Set the version in both files:
   - `pyproject.toml`: `version = "0.2.0"`
   - `apps/web/ui/package.json`: `"version": "0.2.0"`
4. Run `uv lock`. The lock file holds the version of `agentkit` too.
5. In `CHANGELOG.md`, rename `## [Unreleased]` to `## [0.2.0] - <today, YYYY-MM-DD>`. Add a new
   empty `## [Unreleased]` above it.
6. Check the tag before you push it:

   ```bash
   uv run python lessons/40_release/main.py v0.2.0
   ```

   The notes print, with exit 0. An `error:` line means: fix that file first.
7. Open a pull request with the three files and `uv.lock`. Wait for CI. Squash merge.
8. Tag the merge commit on `main` and push only the tag:

   ```bash
   git switch main && git pull
   git tag -a v0.2.0 -m "v0.2.0"
   git push origin v0.2.0
   ```

9. Watch the run: `gh run watch $(gh run list --workflow release.yml --limit 1 --json databaseId --jq '.[0].databaseId')`.
10. Check the result. See "Verify an image" below.

## When the release run fails

| Failed job | What exists | What to do |
|---|---|---|
| `checks` | Only the tag | Delete the tag (below). Fix on a branch. Tag again |
| `images` | The tag, maybe one of the two images | Fix on a branch. Release the next PATCH version |
| `release` | The tag and both images | Run `gh run rerun <run id> --failed`. The images stay |

Delete a tag that nobody has used yet:

```bash
git push origin --delete v0.2.0
git tag -d v0.2.0
```

Do not move a tag after its images are pushed. A person can have pulled `0.2.0` already. Use a new
version for the fix.

## Roll back

A rollback is a deploy of the previous version. Nothing is deleted.

1. Find the previous version: `gh release list`.
2. Set the image tags of the deploy (for example the compose file of lesson 38) to that version,
   for example `:0.1.0`. Deploy again.
3. Write the reason under `## [Unreleased]` in `CHANGELOG.md`. Fix forward in a new PATCH version.

A bad release stays in the list, so the history is true. To stop people from using it, edit its
GitHub Release notes: say which version to use instead.

## Verify an image

### The digest

A tag can move. A digest is the SHA-256 of the image content and cannot move.

```bash
docker buildx imagetools inspect ghcr.io/sathishkumarai/llm-agents-learning-path-api:0.2.0
```

The `Digest:` line is the digest. The `sha-<short>` tag of the same release must show the same
digest. A deploy that must never change pins the digest:

```text
ghcr.io/sathishkumarai/llm-agents-learning-path-api@sha256:<digest>
```

### The signed provenance

The workflow signs a SLSA build provenance for each image with `actions/attest`. The signature
uses a short Sigstore certificate for this repo's workflow. Check it with the GitHub CLI:

```bash
gh attestation verify oci://ghcr.io/sathishkumarai/llm-agents-learning-path-api:0.2.0 \
  --owner SathishKumarAI
```

Exit 0 means: GitHub Actions built this digest in a repo of `SathishKumarAI`. To also check the
exact workflow, add `--signer-workflow SathishKumarAI/llm-agents-learning-path/.github/workflows/release.yml`.
A failure means: do not run the image.

## Check the workflow before a tag

The workflow runs only on a tag, so check it on each change:

```bash
uv run pytest lessons/40_release
docker run --rm -v "$PWD:/repo" -w /repo \
  rhysd/actionlint:1.7.12@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667 -no-color
```

On Windows Git Bash, use `MSYS_NO_PATHCONV=1` and `"$(pwd -W):/repo"`.
