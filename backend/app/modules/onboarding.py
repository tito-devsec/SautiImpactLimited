"""Single-use staff enrollment. Deliver invitation secrets through a verified adult channel."""

import secrets
from datetime import datetime
from uuid import UUID

import pyotp
from fastapi import APIRouter
from pydantic import BaseModel, Field, SecretStr

from ..common import DB, OK, Input, audit, require
from ..db import execute, one
from .auth import Admin, cipher, digest, passwords, throttle

router = APIRouter(prefix="/api/v1", tags=["Staff onboarding"])


class Invitation(Input):
    username: str = Field(pattern=r"^[a-z0-9._-]{3,64}$")


class InviteInfo(BaseModel):
    id: UUID
    token: str
    expires: datetime


class Claim(Input):
    token: SecretStr = Field(min_length=43, max_length=43)
    password: SecretStr = Field(min_length=12, max_length=256)


class Setup(BaseModel):
    otp_secret: str
    username: str


class Confirm(Input):
    token: SecretStr = Field(min_length=43, max_length=43)
    otp: str = Field(pattern=r"^[0-9]{6}$")


def make(s, admin, username, target=None):
    execute(s, "SELECT pg_advisory_xact_lock(hashtextextended(:u,1))", u=username)
    execute(s, "DELETE FROM staff_invite WHERE username=:u AND claimed IS NULL", u=username)
    raw = secrets.token_urlsafe(32)
    r = one(
        s,
        "INSERT INTO staff_invite(secret,username,creator,expires,target) VALUES(:k,:name,:u,now()+interval '24 hours',:target) RETURNING id,expires",
        k=digest(raw),
        name=username,
        u=admin.id,
        target=target,
    )
    audit(s, admin.id, "staff_recovery_invited" if target else "staff_invited", r["id"])
    return InviteInfo(**r, token=raw)


@router.post("/admin/staff/invitations", status_code=201)
def invite(s: DB, admin: Admin, body: Invitation) -> InviteInfo:
    require(
        not one(s, "SELECT 1 FROM staff WHERE username=:u", u=body.username),
        409,
        "username_unavailable",
    )
    return make(s, admin, body.username)


@router.post("/admin/staff/{staff_id}/recovery", status_code=201)
def recover(s: DB, admin: Admin, staff_id: UUID) -> InviteInfo:
    row = one(
        s,
        "SELECT username FROM staff WHERE id=:i AND NOT admin AND (active OR EXISTS(SELECT 1 FROM staff_invite WHERE target=staff.id AND claimed IS NULL)) FOR UPDATE",
        i=staff_id,
    )
    require(row, 404, "staff_not_found")
    execute(s, "UPDATE staff SET active=false WHERE id=:i", i=staff_id)
    execute(s, "DELETE FROM staff_session WHERE staff_id=:i", i=staff_id)
    return make(s, admin, row["username"], staff_id)


@router.delete("/admin/staff/invitations/{invite_id}")
def revoke_invite(s: DB, admin: Admin, invite_id: UUID) -> OK:
    execute(s, "DELETE FROM staff_invite WHERE id=:i AND claimed IS NULL", i=invite_id)
    audit(s, admin.id, "staff_invite_revoked", invite_id)
    return OK()


def pending(s, token):
    key = digest(token.get_secret_value())
    throttle("invite:" + key)
    row = one(
        s,
        "SELECT * FROM staff_invite WHERE secret=:k AND claimed IS NULL AND expires>now() FOR UPDATE",
        k=key,
    )
    require(row, 404, "invite_unavailable")
    return row


@router.post("/auth/invitations/setup")
def setup(s: DB, body: Claim) -> Setup:
    row = pending(s, body.token)
    require(not row["otp_secret"], 409, "setup_already_started")
    otp = pyotp.random_base32()
    execute(
        s,
        "UPDATE staff_invite SET password_hash=:p,otp_secret=:o WHERE id=:i",
        p=passwords.hash(body.password.get_secret_value()),
        o=cipher().encrypt(otp.encode()),
        i=row["id"],
    )
    return Setup(otp_secret=otp, username=row["username"])


@router.post("/auth/invitations/confirm")
def confirm(s: DB, body: Confirm) -> OK:
    row = pending(s, body.token)
    require(row["otp_secret"] and row["password_hash"], 409, "setup_required")
    require(
        pyotp.TOTP(cipher().decrypt(bytes(row["otp_secret"])).decode()).verify(body.otp),
        401,
        "invalid_credentials",
    )
    if row["target"]:
        r = execute(
            s,
            "UPDATE staff SET password_hash=:p,otp_secret=:o,active=true,last_step=-1 WHERE id=:i AND NOT admin AND NOT active",
            p=row["password_hash"],
            o=row["otp_secret"],
            i=row["target"],
        )
        require(r.rowcount, 409, "staff_unavailable")
        execute(s, "DELETE FROM staff_session WHERE staff_id=:i", i=row["target"])
        uid = row["target"]
    else:
        uid = one(
            s,
            "INSERT INTO staff(username,password_hash,otp_secret) VALUES(:u,:p,:o) RETURNING id",
            u=row["username"],
            p=row["password_hash"],
            o=row["otp_secret"],
        )["id"]
    execute(
        s,
        "UPDATE staff_invite SET claimed=now(),password_hash=NULL,otp_secret=NULL WHERE id=:i",
        i=row["id"],
    )
    execute(
        s,
        """UPDATE stakeholder SET account=:uid WHERE account IS NULL AND id IN
        (SELECT partner FROM stakeholder_invitation WHERE invite=:i)""",
        uid=uid,
        i=row["id"],
    )
    school = one(
        s,
        """SELECT school,role FROM school_invitation WHERE invite=:i""",
        i=row["id"],
    )
    if school:
        require(
            one(
                s,
                "SELECT id FROM organization WHERE id=:o AND verified AND kind='school' FOR SHARE",
                o=school["school"],
            ),
            409,
            "school_not_verified",
        )
        execute(
            s,
            "INSERT INTO membership(org,staff_id,role) VALUES(:o,:u,:role)",
            o=school["school"],
            u=uid,
            role=school["role"],
        )
        audit(s, row["creator"], "school_role_" + school["role"], uid)
    execute(
        s,
        """UPDATE adult_binding SET account=:u WHERE account IS NULL AND application IN (
        SELECT r.id FROM public_request r JOIN stakeholder_invitation i ON r.partner=i.partner
        WHERE i.invite=:i AND r.kind='application' AND r.status='approved'
        UNION SELECT application FROM school_invitation WHERE invite=:i)""",
        u=uid,
        i=row["id"],
    )
    audit(s, uid, "staff_enrolled", uid)
    return OK()
