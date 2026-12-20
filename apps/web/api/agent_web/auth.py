"""Login: password hashes, short-lived access tokens, the signed-in user, and the /auth routes.

Owns: Tokens (PyJWT, HS256), PASSWORDS (pwdlib, Argon2id), current_user() and the router with
POST /auth/register and POST /auth/login.
Does not own: where users are stored (accounts.py), rate limits (limits.py), thread owners (app.py).
"""

import asyncio
import time
from dataclasses import dataclass
from functools import cache
from typing import Annotated, Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, Field

from agent_web.limits import take
from agentkit import config

PASSWORDS = PasswordHash.recommended()  # Argon2id; verify() compares in constant time


@cache
def _dummy_hash() -> str:
    """A hash that matches no password. A login for an unknown name checks against it, so it takes
    as long as a wrong password, and the time does not tell which names exist."""
    return PASSWORDS.hash("no password matches this hash")


@dataclass(frozen=True)
class User:
    id: str
    name: str


class Credentials(BaseModel):
    name: str = Field(pattern=config.USERNAME_PATTERN)
    password: str = Field(
        min_length=config.PASSWORD_MIN_CHARS, max_length=config.PASSWORD_MAX_CHARS
    )


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


class Tokens:
    """Sign and read access tokens. No default secret, and a short one is refused at start."""

    def __init__(self, secret: str, ttl_s: int = config.JWT_TTL_S) -> None:
        if len(secret.encode()) < config.JWT_MIN_SECRET_BYTES:
            raise ValueError(
                f"Set JWT_SECRET to {config.JWT_MIN_SECRET_BYTES} bytes or more. Make one: "
                'python -c "import secrets; print(secrets.token_urlsafe(48))"'
            )
        self._secret = secret
        self.ttl_s = ttl_s

    def issue(self, user: User, now: float | None = None) -> str:
        iat = int(time.time() if now is None else now)
        claims = {"sub": user.id, "name": user.name, "iat": iat, "exp": iat + self.ttl_s}
        return jwt.encode(claims, self._secret, algorithm=config.JWT_ALGORITHM)

    def read(self, token: str) -> User:
        try:
            # algorithms is a list of one: a token that says "none" or RS256 is refused.
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[config.JWT_ALGORITHM],
                options={"require": ["sub", "exp", "iat"]},
            )
        except jwt.ExpiredSignatureError:
            raise unauthorized("Your session ended. Log in again.") from None
        except jwt.InvalidTokenError:
            raise unauthorized("Log in first.") from None
        return User(claims["sub"], claims.get("name", ""))


bearer = HTTPBearer(auto_error=False)  # auto_error: we choose the 401 and its text ourselves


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


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201)
async def register(body: Credentials, request: Request) -> dict[str, str]:
    state = request.app.state
    if not state.allow_register:  # 403: the server knows the request and refuses it
        raise HTTPException(403, "Registration is off on this server. Ask its owner for a user.")
    take(state.login_limit, body.name)
    hashed = await asyncio.to_thread(PASSWORDS.hash, body.password)  # about 25 ms of CPU
    user_id = await state.accounts.add_user(body.name, hashed)
    if user_id is None:
        raise HTTPException(409, "This name is taken. Choose another one.")
    return {"id": user_id, "name": body.name}


@router.post("/login")
async def login(body: Credentials, request: Request) -> dict[str, Any]:
    state = request.app.state
    take(state.login_limit, body.name)
    account = await state.accounts.user(body.name)
    stored = account.password_hash if account else _dummy_hash()
    ok = await asyncio.to_thread(PASSWORDS.verify, body.password, stored)
    if account is None or not ok:  # one text for both: do not tell which names exist
        raise unauthorized("Wrong name or password.")
    token = state.tokens.issue(User(account.id, account.name))
    return {"access_token": token, "token_type": "bearer", "expires_in": state.tokens.ttl_s}
