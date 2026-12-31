"""A verified address is an application credential, never a staff session."""

import hmac
import re
import secrets
import smtplib
import ssl
from email.message import EmailMessage
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token
from pydantic import BaseModel, Field, SecretStr

from ..common import DB, ID, Input, require, today
from ..db import engine, execute, one, settings
from ..integrations.nextsms import NextSMS, ProviderFailure
from . import auth, outreach
from .workspaces import WorkspaceToken, resolve_workspace

router = APIRouter(prefix="/api/v1/auth", tags=["Verified adult entry"])
Channel = Literal["phone", "email", "google"]


class Start(Input):
    channel: Channel
    address: str = Field(default="", max_length=254)


class Challenge(BaseModel):
    challenge: str
    client_id: str | None = None


class Proof(Input):
    challenge: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")
    credential: SecretStr = Field(min_length=6, max_length=8192)


class Verified(BaseModel):
    step: Literal["details", "pending", "activate", "declined", "authenticator"]
    ticket: str | None = None
    email: str | None = None
    phone: str | None = None


class Bound(Input):
    ticket: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")


class Apply(Bound):
    school: bool
    profile: outreach.Application


class Complete(Bound):
    otp: str = Field(pattern=r"^[0-9]{6}$")


def stage(s, channel, payload):
    key = secrets.token_urlsafe(32)
    execute(
        s,
        "INSERT INTO adult_challenge(digest,channel,payload) VALUES(:d,:c,:p)",
        d=auth.digest(key),
        c=channel,
        p=outreach.seal(payload),
    )
    return key


def consume(s, key, channels):
    row = one(
        s,
        """DELETE FROM adult_challenge WHERE digest=:d AND expires>now()
        RETURNING channel,payload""",
        d=auth.digest(key),
    )
    require(row and row["channel"] in channels, 401, "invalid_pass")
    return row["channel"], outreach.unseal(row["payload"])


def deliver(channel, address, code):
    cfg = settings()
    message = f"Sauti Impact: {code}. Expires in 5 minutes. Do not share this code."
    if channel == "phone":
        client = NextSMS(cfg.nextsms_api_token.get_secret_value(), cfg.nextsms_sender)
        try:
            result = client.send(address, message, uuid4().hex, "live")
            require(result.state in ("accepted", "delivered"), 503, "delivery_unavailable")
        except ProviderFailure:
            require(False, 503, "delivery_unavailable")
        finally:
            client.close()
    else:
        mail = EmailMessage()
        mail["Subject"] = "Sauti Impact"
        mail["To"] = address
        mail["From"] = cfg.smtp_sender
        mail.set_content(message)
        try:
            with smtplib.SMTP_SSL(
                cfg.smtp_host, cfg.smtp_port, timeout=10, context=ssl.create_default_context()
            ) as smtp:
                smtp.login(cfg.smtp_username, cfg.smtp_password.get_secret_value())
                smtp.send_message(mail)
        except (OSError, smtplib.SMTPException):
            require(False, 503, "delivery_unavailable")


@router.post("/challenge")
def challenge(s: DB, body: Start) -> Challenge:
    cfg = settings()
    key_secret = cfg.sms_phone_key
    require(key_secret and len(key_secret.get_secret_value()) >= 32, 503, "identity_unavailable")
    channel = body.channel
    address = body.address.strip()
    if channel == "google":
        require(cfg.google_client_id, 503, "google_unavailable")
        return Challenge(challenge=stage(s, channel, {}), client_id=cfg.google_client_id)
    if channel == "phone":
        require(re.fullmatch(r"(?:0|\+?255)[67][0-9]{8}", address), 422, "invalid_input")
        address = "255" + address[-9:]
        enabled = (
            cfg.verification_sms
            and cfg.sms_mode == "live"
            and cfg.sms_live_approved
            and cfg.nextsms_api_token
            and cfg.nextsms_sender
        )
        limit = cfg.sms_daily_limit
    else:
        require(
            re.fullmatch(r"[a-zA-Z0-9._+%-]{1,64}@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+", address),
            422,
            "invalid_input",
        )
        enabled = (
            cfg.verification_email
            and cfg.email_mode == "live"
            and cfg.email_live_approved
            and cfg.smtp_host
            and cfg.smtp_username
            and cfg.smtp_password
            and cfg.smtp_sender
        )
        limit = cfg.email_daily_limit
    require(enabled, 503, "delivery_unavailable")
    auth.throttle("send:" + address.casefold())
    with engine().begin() as conn:
        budget = one(
            conn,
            """INSERT INTO verification_budget(channel,day,used) VALUES(:c,:d,1)
          ON CONFLICT(channel,day) DO UPDATE SET used=verification_budget.used+1 RETURNING used""",
            c=channel,
            d=today(),
        )
    require(budget["used"] <= limit, 429, "retry_later")
    code = f"{secrets.randbelow(1000000):06d}"
    key = stage(s, channel, dict(address=address, code=code))
    deliver(channel, address, code)
    return Challenge(challenge=key)


def google_identity(token, nonce):
    client = settings().google_client_id
    require(client, 503, "google_unavailable")
    try:
        request = Request()
        claims = verify_oauth2_token(
            token, lambda *a, **kw: request(*a, **kw, timeout=6), audience=client
        )
    except (ValueError, GoogleAuthError, TypeError, KeyError):
        require(False, 401, "invalid_pass")
    require(
        claims.get("nonce") == nonce
        and claims.get("email_verified") is True
        and claims.get("email")
        and claims.get("sub"),
        401,
        "invalid_pass",
    )
    return claims["sub"], claims["email"]


@router.post("/verify")
def verify(s: DB, body: Proof) -> Verified:
    auth.throttle("challenge:" + body.challenge)
    channel, data = consume(s, body.challenge, ("phone", "email", "google"))
    credential = body.credential.get_secret_value()
    if channel == "google":
        value, address = google_identity(credential, body.challenge)
    else:
        require(
            credential.isascii() and secrets.compare_digest(data["code"], credential),
            401,
            "invalid_pass",
        )
        value = address = data["address"]
    key = settings().sms_phone_key
    require(key and len(key.get_secret_value()) >= 32, 503, "identity_unavailable")
    subject = hmac.digest(
        key.get_secret_value().encode(), f"adult:{channel}:{value}".encode(), "sha256"
    ).hex()
    row = one(
        s,
        """SELECT b.account,r.status FROM adult_binding b LEFT JOIN public_request r
        ON r.id=b.application WHERE b.subject=:k""",
        k=subject,
    )
    if row and row["account"]:
        return Verified(step="authenticator", ticket=stage(s, "login", dict(subject=subject)))
    if row and row["status"]:
        return Verified(
            step={"approved": "activate", "closed": "declined", "declined": "declined"}.get(
                row["status"], "pending"
            )
        )
    contact = {"phone": "+" + address} if channel == "phone" else {"email": address}
    return Verified(
        step="details", ticket=stage(s, "apply", dict(subject=subject, **contact)), **contact
    )


@router.post("/apply", status_code=201)
def apply(s: DB, body: Apply) -> ID:
    _, data = consume(s, body.ticket, ("apply",))
    profile = body.profile
    require(
        all(getattr(profile, k) == v for k, v in data.items() if k != "subject"),
        422,
        "contact_mismatch",
    )
    result = outreach.apply_school(s, profile) if body.school else outreach.apply(s, profile)
    r = execute(
        s,
        """INSERT INTO adult_binding(subject,application) VALUES(:k,:i)
        ON CONFLICT(subject) DO UPDATE SET application=:i
        WHERE adult_binding.application IS NULL AND adult_binding.account IS NULL""",
        k=data["subject"],
        i=result.id,
    )
    require(r.rowcount, 409, "review_unavailable")
    return result


@router.post("/complete")
def complete(s: DB, body: Complete) -> WorkspaceToken:
    _, data = consume(s, body.ticket, ("login",))
    auth.throttle("mfa:" + data["subject"])
    row = one(
        s,
        """SELECT u.* FROM staff u JOIN adult_binding b ON b.account=u.id
        WHERE b.subject=:k AND u.active AND NOT u.admin""",
        k=data["subject"],
    )
    require(row, 401, "invalid_credentials")
    return resolve_workspace(s, auth.second_factor(s, row, body.otp))
