import hashlib
import secrets
import time
from datetime import datetime
from typing import Annotated
from uuid import UUID

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr

from ..common import DB, OK, Input, audit, require
from ..db import engine, execute, one, settings

router = APIRouter(prefix="/api/v1/auth", tags=["Staff sessions"])
passwords = PasswordHasher()
dummy = passwords.hash(secrets.token_hex(32))


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def cipher():
    key = settings().encryption_key
    require(key, 503, "encryption_unavailable")
    return Fernet(key.get_secret_value())


class Login(Input):
    username: str = Field(pattern=r"^[a-z0-9._-]{3,64}$")
    password: SecretStr = Field(min_length=12, max_length=256)
    otp: str = Field(pattern=r"^[0-9]{6}$")


class Token(BaseModel):
    access_token: str
    expires_at: datetime
    token_type: str = "bearer"


class Staff(BaseModel):
    id: UUID
    username: str
    admin: bool


bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def principal(s: DB, auth: Credentials) -> Staff:
    require(auth, 401, "session_required")
    row = one(
        s,
        """SELECT u.id,username,admin FROM staff u JOIN staff_session t ON u.id=t.staff_id
        WHERE t.digest=:key AND u.active AND t.expires>now()""",
        key=digest(auth.credentials),
    )
    require(row, 401, "session_expired")
    return Staff(**row)


User = Annotated[Staff, Depends(principal)]


def admin(user: User):
    require(user.admin, 403, "admin_required")
    return user


Admin = Annotated[Staff, Depends(admin)]


def throttle(subject):
    # Commit separately so failed sign-ins consume the attempt budget.
    with engine().begin() as conn:
        attempt = one(
            conn,
            """INSERT INTO login_attempt(subject,attempts) VALUES (:k,1)
        ON CONFLICT(subject) DO UPDATE SET
          attempts=CASE WHEN login_attempt.window_start < now()-interval '5 minutes' THEN 1 ELSE login_attempt.attempts+1 END,
          window_start=CASE WHEN login_attempt.window_start < now()-interval '5 minutes' THEN now() ELSE login_attempt.window_start END
        RETURNING attempts""",
            k=digest(subject),
        )
    require(attempt["attempts"] <= 8, 429, "retry_later")


def issue(s, user_id) -> Token:
    raw = secrets.token_urlsafe(32)
    row = one(
        s,
        "INSERT INTO staff_session VALUES(:k,:u,now()+interval '30 minutes') RETURNING expires",
        k=digest(raw),
        u=user_id,
    )
    return Token(access_token=raw, expires_at=row["expires"])


@router.post("/login")
def login(body: Login, s: DB) -> Token:
    throttle(body.username)
    row = one(s, "SELECT * FROM staff WHERE username=:name AND active", name=body.username)
    try:
        passwords.verify(row["password_hash"] if row else dummy, body.password.get_secret_value())
    except VerifyMismatchError:
        require(False, 401, "invalid_credentials")
    require(row, 401, "invalid_credentials")
    otp = pyotp.TOTP(cipher().decrypt(bytes(row["otp_secret"])).decode())
    now = int(time.time())
    require(otp.verify(body.otp, for_time=now), 401, "invalid_credentials")
    used = execute(
        s, "UPDATE staff SET last_step=:n WHERE id=:u AND last_step<:n", n=now // 30, u=row["id"]
    )
    require(used.rowcount == 1, 401, "invalid_credentials")
    audit(s, row["id"], "login")
    return issue(s, row["id"])


@router.get("/me")
def me(user: User) -> Staff:
    return user


def revoke(s, auth):
    result = execute(
        s, "DELETE FROM staff_session WHERE digest=:d AND expires>now()", d=digest(auth.credentials)
    )
    require(result.rowcount == 1, 401, "session_expired")


@router.post("/logout")
def logout(s: DB, user: User, auth: Credentials) -> OK:
    revoke(s, auth)
    audit(s, user.id, "logout")
    return OK()


@router.post("/refresh")
def refresh(s: DB, user: User, auth: Credentials) -> Token:
    """Rotate an active bearer token. An expired session requires a new login."""
    revoke(s, auth)
    return issue(s, user.id)
