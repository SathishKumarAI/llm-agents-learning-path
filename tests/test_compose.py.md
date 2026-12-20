# `tests/test_compose.py`

## What this file does
It checks the container rules of lesson 38 with no Docker. Each service has a health check. Each
image tag is a version. No secret is a literal. `.dockerignore` keeps `.env` out. It does not build
or start an image.

## Why it exists
A review finds a missing health check once. The next change can remove it again. CI has no Docker
step for these files, so a fast test that reads them is the guard.

## How to think about it
Parse the files, do not grep them. `yaml.safe_load` gives the real structure of `compose.yaml`, so
a word in a comment cannot pass or fail a test. `pyyaml` was already in `uv.lock` (LangChain needs
it), so the test adds no package.

## Block by block

### Block 1: what a pinned tag is

```python
def pinned(image: str) -> bool:
    """True for name:1.2.3 or name:1.2.3-alpine. False for no tag, `latest`, or a major only."""
    _, _, tag = image.rpartition(":")
    return "/" not in tag and re.match(r"\d+\.\d+", tag) is not None
```

- **What:** a tag must start with at least `major.minor`.
- **Why `"/" not in tag`:** `localhost:5000/postgres` has a colon too. The part after it is a
  path, not a tag.
- **Why not only "not latest":** `17-alpine` is not `latest`, but it also moves to new releases.

### Block 2: health checks and start order

```python
def test_every_service_has_a_health_check():
    missing = [name for name, svc in SERVICES.items() if "healthcheck" not in svc]
    assert not missing, f"no healthcheck: {missing}"


def test_depends_on_waits_for_healthy():
    for name, svc in SERVICES.items():
        for dep, rule in svc.get("depends_on", {}).items():
            assert rule == {"condition": "service_healthy"}, f"{name} -> {dep}: {rule}"
```

- **What:** each service has a `healthcheck`, and each `depends_on` waits for it.
- **Why:** `depends_on: [postgres]` alone waits only for "started". The API then fails its first
  connection.

### Block 3: every image, also in the Dockerfiles

```python
    images = [svc["image"] for svc in SERVICES.values() if "image" in svc]
    for dockerfile in DOCKERFILES:
        text = dockerfile.read_text(encoding="utf-8")
        images += re.findall(r"^FROM\s+(\S+)", text, re.MULTILINE)
        images += re.findall(r"COPY --from=(\S+:\S+)", text)  # an image, not a stage name
    assert len(images) >= 7, images  # postgres, api, ui, ollama, python, uv, node, nginx
```

- **What:** collect the images of `compose.yaml`, the `FROM` lines, and `COPY --from=` an image.
- **Why `:` in the `COPY` pattern:** `--from=build` is a stage of the same file, not an image.
- **Why the count:** if the regex finds nothing, a "no bad tags" test passes with zero tags.

### Block 4: no secret in a literal

```python
            if SECRET_NAME.search(key) or re.search(r"://[^/]*:[^/]*@", str(value)):
                assert "${" in str(value), f"{name}.{key} must come from .env, not a literal"
```

- **What:** a name with PASSWORD, SECRET, TOKEN or KEY, or a URL with `user:password@`, must use
  `${...}`.
- **Why the URL case:** `DATABASE_URL` has no secret word in its name. Its password is in the
  value.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `pin these to a version: ['ollama/ollama:latest']` | A tag is `latest` | Use the exact release tag |
| `postgres.POSTGRES_PASSWORD must come from .env, not a literal` | A password is written in `compose.yaml` | Use `${POSTGRES_PASSWORD:?...}` and put the value in `.env` |

Both messages came from a test run on 2026-12-19, with a broken copy of `compose.yaml`.

## Try it

1. In `compose.yaml`, change `ollama/ollama:0.40.22` to `ollama/ollama:latest`. Run
   `uv run pytest tests/test_compose.py`. Check: one test fails with the first message above.
   Change it back.
