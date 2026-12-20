"""Shared setup for the web API tests: a JWT secret that exists only in a test run.

Owns: the autouse fixture that sets config.JWT_SECRET. create_app() reads it at call time.
Does not own: a test's user. Each test file signs in its own way (test_auth.py for real).
"""

import pytest

from agentkit import config

# A test value, not a secret: no server outside a test run uses it.
TEST_JWT_SECRET = "test-only-" + "x" * 40


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr(config, "JWT_SECRET", TEST_JWT_SECRET)
    return TEST_JWT_SECRET
