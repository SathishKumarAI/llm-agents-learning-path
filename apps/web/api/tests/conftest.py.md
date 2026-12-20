# `apps/web/api/tests/conftest.py`

## What this file does
An autouse fixture that sets `config.JWT_SECRET` to a test value for each test in this folder.
pytest loads `conftest.py` by itself.

## Why it exists
`create_app()` refuses to start with no secret (lesson 37). CI has no `.env`. Each test needs a
secret, and no test should need its own copy of one.

## How to think about it
The value is a test value, not a secret: no server outside a test run uses it. A real secret
comes only from `.env` or the shell.

## Block by block

### Block 1: the fixture

```python
@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr(config, "JWT_SECRET", TEST_JWT_SECRET)
    return TEST_JWT_SECRET
```

- **What:** `monkeypatch` puts the old value back after each test.
- **Why this works:** `create_app()` reads `config.JWT_SECRET` when it is called, not at import.
- **Return value:** a test that needs the secret (to make an expired token) asks for the fixture
  by name: `def test_x(jwt_secret): ...`.

## Try it
1. Remove `autouse=True`. Run `uv run pytest apps/web`. Check: tests fail with `Set JWT_SECRET to
   32 bytes or more.`
