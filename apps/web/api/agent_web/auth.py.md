# `apps/web/api/agent_web/auth.py`

## What this file does
It hashes passwords (pwdlib, Argon2id), signs and reads access tokens (PyJWT, HS256), and gives
the signed-in user to each route (`current_user`). It has the two login routes:
`POST /auth/register` and `POST /auth/login`. It does not store users (`accounts.py`).

## Why it exists
Before lesson 37, anyone who reached the API could read every chat and run the agent. A login
gives each request a user. Then `checks.py` can say "this thread is not yours".

## How to think about it
The simplest login is a password in each request. That sends the password many times, and the
server hashes it each time (about 25 ms). A token is better: log in once, then send a signed
note that says "I am user u1 until 10:15".

| Part | Library | Why this one |
|---|---|---|
| Password hash | `pwdlib`, `PasswordHash.recommended()` | Argon2id with safe settings; `verify()` compares in constant time |
| Token | `PyJWT`, HS256 | One shared secret, one server. RS256 is for many servers that only verify |
| Header | FastAPI `HTTPBearer` | Reads `Authorization: Bearer ...` and shows the lock in `/docs` |

| Status | When | Why this code |
|---|---|---|
| 401 | No token, a bad token, an expired token, a wrong password | "Who are you?" The client must log in |
| 403 | Register while `WEB_REGISTER=0` | The server knows the request and refuses it for everyone |
| 409 | Register with a taken name | The request clashes with the state |
| 422 | A name or password that breaks the rules | The body is wrong |

The token is a JWT: three base64 parts, `header.claims.signature`. Anyone can read the claims.
Only a holder of the secret can make a valid signature. So never put a secret in the claims.

## Block by block

### Block 1: a dummy hash for unknown names

```python
@cache
def _dummy_hash() -> str:
    """A hash that matches no password. A login for an unknown name checks against it, so it takes
    as long as a wrong password, and the time does not tell which names exist."""
    return PASSWORDS.hash("no password matches this hash")
```

- **What:** a login for a name that does not exist still runs one Argon2 check.
- **Why:** with no check, an unknown name answers in 1 ms and a known name in 25 ms. An attacker
  could list the user names from the time alone.
- **Why `@cache`:** it is made once, at the first login, not at import. An import stays fast.

### Block 2: the rules of a name and a password

```python
class Credentials(BaseModel):
    name: str = Field(pattern=config.USERNAME_PATTERN)
    password: str = Field(
        min_length=config.PASSWORD_MIN_CHARS, max_length=config.PASSWORD_MAX_CHARS
    )
```

- **What:** a name is 3 to 40 characters, lower case. A password is 12 to 128 characters.
- **Why a maximum:** Argon2 hashes any length, but a 1 MB password costs CPU. 128 is plenty.
- **Why lower case only:** "Ada" and "ada" cannot be two users who look the same.

### Block 3: the token signer refuses a weak secret

```python
def __init__(self, secret: str, ttl_s: int = config.JWT_TTL_S) -> None:
    if len(secret.encode()) < config.JWT_MIN_SECRET_BYTES:
        raise ValueError(
            f"Set JWT_SECRET to {config.JWT_MIN_SECRET_BYTES} bytes or more. Make one: "
            'python -c "import secrets; print(secrets.token_urlsafe(48))"'
        )
```

- **What:** an empty or short secret stops the app at start, with the command that makes one.
- **Why 32 bytes:** HS256 uses SHA-256. RFC 7518 asks for a key of at least the hash size. A
  short secret can be found by brute force from one token.
- **Other option, not used:** a random secret at each start. Then every restart logs everyone
  out, and two workers would not accept each other's tokens.

### Block 4: read a token

```python
claims = jwt.decode(
    token,
    self._secret,
    algorithms=[config.JWT_ALGORITHM],
    options={"require": ["sub", "exp", "iat"]},
)
```

- **What:** check the signature and the expiry, and give the user back.
- **Why `algorithms=[...]`:** a token names its own algorithm. A list of one refuses a token that
  says `none` (no signature). `test_auth.py` sends such a token and gets a 401.
- **Why `require`:** a token with no `exp` would never expire. PyJWT checks `exp` only if it is
  there, so we ask for it.
- **The two texts:** an expired token says "Your session ended. Log in again."; any other bad
  token says "Log in first.". The page shows the text on the login form.

### Block 5: the signed-in user for each route

```python
async def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    """Every route that needs a login depends on this. Tests can override it."""
    if credentials is None:
        raise unauthorized("Log in first.")
    user = request.app.state.tokens.read(credentials.credentials)
    request.state.user = user.name  # for the request log line (logs.py)
    return user
```

- **What:** a dependency. A route that lists it gets a `User`, or the request gets a 401.
- **Why `auto_error=False` on `HTTPBearer`:** we choose the status and the text. The 401 has
  `WWW-Authenticate: Bearer`, as RFC 6750 asks.
- **`request.state.user` (lesson 39):** the request log line (`logs.py`) shows who made the
  request. It reads the name from the request's state after the route ends.
- **Why no database read here:** the signature proves the claims. A read on each request would
  cost time. The trade: a token stays valid for 15 minutes, even if you remove the user.

### Block 6: login

```python
account = await state.accounts.user(body.name)
stored = account.password_hash if account else _dummy_hash()
ok = await asyncio.to_thread(PASSWORDS.verify, body.password, stored)
if account is None or not ok:  # one text for both: do not tell which names exist
    raise unauthorized("Wrong name or password.")
```

- **What:** one text and one timing for an unknown name and a wrong password.
- **Why `asyncio.to_thread`:** Argon2 holds the CPU for about 25 ms. In the event loop, every
  other request would wait. A thread lets them go on.
- **Rate limit:** `take(state.login_limit, body.name)` runs first. Five tries, then one each 12 s
  for that name. A guesser gets a 429.

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| `ValueError: Set JWT_SECRET to 32 bytes or more.` at start | No `JWT_SECRET` in `.env` or the shell | Make one with the command in the message |
| Everyone is logged out after a restart | You changed `JWT_SECRET` | Keep one secret. A new secret makes every old token invalid, on purpose |
| `401 Your session ended. Log in again.` after 15 minutes | The token expired (`JWT_TTL_S`) | Log in again. A refresh token is an exercise |
| `403` on register | `WEB_REGISTER=0` | Set it to `1`, make the user, set it back |

## Try it
1. Log in with curl and decode the middle part of the token with `base64 -d`. Check: you can read
   `sub`, `name` and `exp`, with no secret.
2. Change one character of the token and call `GET /threads`. Check: 401 "Log in first.".
3. Set `JWT_TTL_S = 5`, log in, wait 6 s. Check: 401 "Your session ended. Log in again.".
