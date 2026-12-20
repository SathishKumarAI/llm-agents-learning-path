# `apps/web/api/tests/test_auth.py`

## What this file does
Tests of the real login: register, login, and tokens (bad, expired, forged, `alg: none`). Also the
401, 403 and 409 cases, the Argon2 hash, and two users who cannot touch each other's threads.
The last test walks every route and checks that it has the login and the owner check.

## Why it exists
A login bug does not crash. It lets the wrong person in, and every other test still passes. Only
a test that tries to get in the wrong way finds it.

## How to think about it
Each test asks "can I get in without the right key?". The isolation test is the main one: bob
tries all seven thread routes on ada's thread, and each one must be a 404.

## Block by block

### Block 1: a real login, no override

```python
def login(c: TestClient, name: str) -> dict[str, str]:
    """Register `name`, log in, and return the header for the token."""
    assert c.post("/auth/register", json={"name": name, "password": PASSWORD}).status_code == 201
    r = c.post("/auth/login", json={"name": name, "password": PASSWORD})
```

- **What:** unlike the other test files, this one does not replace `current_user`. Each request
  carries a real JWT.

### Block 2: bob tries everything on ada's thread

```python
# 404, the same as a thread that does not exist: bob cannot learn that the ID is real.
assert [r.status_code for r in bob_tries] == [404] * 7
assert c.get("/threads/no-such-id/messages", headers=bob).json() == bob_tries[0].json()
```

- **What:** read, pending, files, a message, a resume, an upload, a delete. All 404, and the same
  body as an ID that does not exist.
- **Then:** ada still has her thread and her paused call, and `a.txt` was not written. Bob's
  resume did not approve ada's write.

### Block 3: every route, checked by its dependencies

```python
for route in routes:
    used = calls(route.dependant)
    if route.path not in public:
        assert current_user in used, f"{route.path} has no login"
    if "{thread_id}" in route.path:
        assert own_thread in used, f"{route.path} has no owner check"
```

- **What:** FastAPI keeps a tree of dependencies for each route (`route.dependant`). The test
  walks it.
- **Why:** the next lesson adds a route. If it forgets the owner check, this test names it.
- **Found while writing it:** FastAPI 0.168 keeps an included router as one `_IncludedRouter`
  entry in `app.routes`. The auth routes were not in the list. The test adds `auth_router.routes`.
- **Measured:** with `dependencies=OWNED` removed from `GET /pending`, this test and the
  isolation test failed.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `assert 11 >= 12` | The auth routes are inside `_IncludedRouter` | Add `auth_router.routes` to the list |
| A test is slow | Each register and login runs Argon2 (about 25 ms each) | Keep the login in the tests that need it; others override `current_user` |

## Try it
1. Change `own_thread` to raise 403. Check: the isolation test fails with `403 != 404`.
