"""The container rules of lesson 38, checked with no Docker: compose.yaml, Dockerfiles, ignores.

Owns: the rules that a review can forget: health checks, pinned tags, no secret in a literal.
Does not own: if the images build or start (`docker compose build`, `up --wait` do that).
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
SERVICES: dict = COMPOSE["services"]
DOCKERFILES = sorted((ROOT / "docker").glob("*.Dockerfile"))
SECRET_NAME = re.compile(r"PASSWORD|SECRET|TOKEN|KEY", re.IGNORECASE)


def pinned(image: str) -> bool:
    """True for name:1.2.3 or name:1.2.3-alpine. False for no tag, `latest`, or a major only."""
    _, _, tag = image.rpartition(":")
    return "/" not in tag and re.match(r"\d+\.\d+", tag) is not None


def test_every_service_has_a_health_check():
    missing = [name for name, svc in SERVICES.items() if "healthcheck" not in svc]
    assert not missing, f"no healthcheck: {missing}"


def test_depends_on_waits_for_healthy():
    for name, svc in SERVICES.items():
        for dep, rule in svc.get("depends_on", {}).items():
            assert rule == {"condition": "service_healthy"}, f"{name} -> {dep}: {rule}"


def test_every_image_tag_is_pinned_to_a_version():
    images = [svc["image"] for svc in SERVICES.values() if "image" in svc]
    for dockerfile in DOCKERFILES:
        text = dockerfile.read_text(encoding="utf-8")
        images += re.findall(r"^FROM\s+(\S+)", text, re.MULTILINE)
        images += re.findall(r"COPY --from=(\S+:\S+)", text)  # an image, not a stage name
    assert len(images) >= 7, images  # postgres, api, ui, ollama, python, uv, node, nginx
    bad = [image for image in images if not pinned(image)]
    assert not bad, f"pin these to a version: {bad}"


def test_pinned_refuses_latest_and_major_only_tags():
    assert pinned("postgres:17.12-alpine")
    assert pinned("ghcr.io/astral-sh/uv:0.11.32")
    assert not pinned("ollama/ollama:latest")
    assert not pinned("postgres:17-alpine")
    assert not pinned("localhost:5000/postgres")  # a registry port is not a tag


def test_no_secret_is_a_literal_in_environment():
    for name, svc in SERVICES.items():
        for key, value in svc.get("environment", {}).items():
            # A password inside a URL counts too: user:password@host.
            if SECRET_NAME.search(key) or re.search(r"://[^/]*:[^/]*@", str(value)):
                assert "${" in str(value), f"{name}.{key} must come from .env, not a literal"


def test_dockerignore_keeps_secrets_and_local_state_out_of_images():
    lines = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    for entry in (".env", ".venv", "**/node_modules", ".agent"):
        assert entry in lines, f".dockerignore needs {entry}"
