"""Explicit adult verification and school-issued learner/guardian access.

No staff privileges are inherited by children or guardians. No public enrollment.
"""

import secrets
from datetime import date, timedelta
from typing import Annotated, Literal
from uuid import UUID

from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, SecretStr

from ..common import DB, ID, OK, Input, audit, require, today
from ..crypto import staff_cipher
from ..db import execute, one, rows
from .auth import Admin, Credentials, Staff, Token, User, digest, dummy, passwords, throttle

router = APIRouter(prefix="/api/v1", tags=["School access"])
AgeBand = Literal["6-9", "10-12", "13-19"]


class FocalAssignment(Input):
    staff_id: UUID
    female_teacher_verified: Literal[True]
    safeguarding_trained: Literal[True]


class PartnerAssignment(Input):
    ngo_id: UUID
    authorized: bool


def verified_school(s, school_id):
    require(
        one(
            s, "SELECT 1 FROM organization WHERE id=:i AND kind='school' AND verified", i=school_id
        ),
        404,
        "school_not_found",
    )


def focal(s, school_id, staff_id):
    return one(
        s,
        """SELECT 1 FROM school_focal f JOIN membership m ON m.org=f.school AND m.staff_id=f.staff_id
      JOIN organization o ON o.id=f.school JOIN staff u ON u.id=f.staff_id
      WHERE f.school=:o AND f.staff_id=:u AND m.role IN ('teacher','matron','safeguarding') AND o.verified AND u.active""",
        o=school_id,
        u=staff_id,
    )


def require_focal(s, school_id, staff_id):
    require(focal(s, school_id, staff_id), 403, "verified_focal_required")


@router.put("/admin/schools/{school_id}/focal")
def assign_focal(s: DB, user: Admin, school_id: UUID, body: FocalAssignment) -> OK:
    verified_school(s, school_id)
    require(body.staff_id != user.id, 403, "self_assignment")
    require(
        not one(
            s,
            "SELECT 1 FROM school_welfare WHERE school=:o AND staff_id=:u",
            o=school_id,
            u=body.staff_id,
        ),
        403,
        "independent_officer_required",
    )
    require(
        one(
            s,
            """SELECT 1 FROM membership m JOIN staff u ON u.id=m.staff_id
      WHERE m.org=:o AND m.staff_id=:u AND u.active AND NOT u.admin AND m.role IN ('teacher','matron','safeguarding')""",
            o=school_id,
            u=body.staff_id,
        ),
        422,
        "invalid_focal",
    )
    execute(
        s,
        """INSERT INTO school_focal(school,staff_id,verified_by) VALUES(:o,:u,:a)
      ON CONFLICT(school) DO UPDATE SET staff_id=excluded.staff_id,verified_by=excluded.verified_by,verified_at=now()""",
        o=school_id,
        u=body.staff_id,
        a=user.id,
    )
    audit(s, user.id, "focal_verified", school_id)
    return OK()


@router.put("/admin/schools/{school_id}/event-partners")
def assign_partner(s: DB, user: Admin, school_id: UUID, body: PartnerAssignment) -> OK:
    verified_school(s, school_id)
    require(
        one(s, "SELECT 1 FROM organization WHERE id=:i AND kind='ngo' AND verified", i=body.ngo_id),
        422,
        "invalid_partner",
    )
    if body.authorized:
        execute(
            s,
            "INSERT INTO school_event_partner VALUES(:o,:n,:u) ON CONFLICT DO NOTHING",
            o=school_id,
            n=body.ngo_id,
            u=user.id,
        )
    else:
        execute(
            s,
            "DELETE FROM school_event_partner WHERE school=:o AND ngo=:n",
            o=school_id,
            n=body.ngo_id,
        )
    audit(
        s,
        user.id,
        "event_partner_authorized" if body.authorized else "event_partner_revoked",
        school_id,
    )
    return OK()


class LearnerInput(Input):
    age_band: AgeBand
    consent_basis: Literal["parent", "school"]
    consent_confirmed: Literal[True]
    consent_until: date


class Learner(ID):
    code: str
    age_band: AgeBand
    consent_basis: Literal["parent", "school"]
    consent_until: date
    active: bool


class LearnerEnrollment(Learner):
    username: str
    password: str
    role: Literal["student", "guardian"]


def check_consent(body):
    require(
        (body.age_band == "6-9") == (body.consent_basis == "parent"), 422, "invalid_consent_basis"
    )
    require(
        today() <= body.consent_until <= today() + timedelta(days=366),
        422,
        "invalid_consent_expiry",
    )


@router.post("/schools/{school_id}/learners", status_code=201)
def enroll(s: DB, user: User, school_id: UUID, body: LearnerInput) -> LearnerEnrollment:
    require_focal(s, school_id, user.id)
    check_consent(body)
    code = "SI-" + secrets.token_hex(8).upper()
    person = one(
        s,
        """INSERT INTO learner_profile(school,code,age_band,consent_basis,consent_until,created_by)
      VALUES(:o,:code,:age_band,:consent_basis,:consent_until,:u)
      RETURNING id,code,age_band,consent_basis,consent_until,active""",
        o=school_id,
        code=code,
        u=user.id,
        **body.model_dump(exclude={"consent_confirmed"}),
    )
    role = "guardian" if body.age_band == "6-9" else "student"
    username = "p-" + secrets.token_hex(12)
    password = secrets.token_urlsafe(24)
    execute(
        s,
        """INSERT INTO portal_account(learner_id,role,username,password_hash) VALUES(:i,:r,:u,:p)""",
        i=person["id"],
        r=role,
        u=username,
        p=passwords.hash(password),
    )
    audit(s, user.id, "learner_enrolled", person["id"])
    return LearnerEnrollment(**person, role=role, username=username, password=password)


@router.get("/schools/{school_id}/learners")
def list_learners(s: DB, user: User, school_id: UUID) -> list[Learner]:
    require_focal(s, school_id, user.id)
    return rows(
        s,
        "SELECT id,code,age_band,consent_basis,consent_until,active FROM learner_profile WHERE school=:o ORDER BY code LIMIT 200",
        o=school_id,
    )


class ConsentUpdate(Input):
    consent_confirmed: bool
    consent_until: date | None = None


@router.put("/schools/{school_id}/learners/{learner_id}/consent")
def consent(s: DB, user: User, school_id: UUID, learner_id: UUID, body: ConsentUpdate) -> OK:
    require_focal(s, school_id, user.id)
    learner = one(
        s,
        "SELECT id FROM learner_profile WHERE id=:i AND school=:o FOR UPDATE",
        i=learner_id,
        o=school_id,
    )
    require(learner, 404, "learner_not_found")
    if body.consent_confirmed:
        require(
            body.consent_until and today() <= body.consent_until <= today() + timedelta(days=366),
            422,
            "invalid_consent_expiry",
        )
        execute(
            s,
            "UPDATE learner_profile SET active=true,consent_at=now(),consent_until=:d WHERE id=:i",
            d=body.consent_until,
            i=learner_id,
        )
    else:
        execute(s, "UPDATE learner_profile SET active=false WHERE id=:i", i=learner_id)
        execute(s, "DELETE FROM participation_link WHERE learner=:i", i=learner_id)
        execute(s, "UPDATE portal_account SET active=false WHERE learner_id=:i", i=learner_id)
        execute(
            s,
            "UPDATE pad_request SET status='cancelled',updated=now() WHERE learner_id=:i AND status IN ('pending','approved')",
            i=learner_id,
        )
        execute(
            s,
            "DELETE FROM portal_session WHERE account_id IN (SELECT id FROM portal_account WHERE learner_id=:i)",
            i=learner_id,
        )
        execute(
            s,
            "UPDATE event_rsvp SET status=CASE WHEN event_id IN (SELECT id FROM accessible_event WHERE starts_at>now()) THEN 'cancelled' ELSE status END,support_cipher=:empty,support_erased=true WHERE learner_id=:i",
            empty=staff_cipher().encrypt(b"[]"),
            i=learner_id,
        )
    audit(
        s,
        user.id,
        "consent_confirmed" if body.consent_confirmed else "consent_withdrawn",
        learner_id,
    )
    return OK()


class PortalCredentials(Input):
    username: str = Field(pattern=r"^p-[a-f0-9]{24}$")
    password: SecretStr = Field(min_length=12, max_length=256)


class PortalPrincipal(BaseModel):
    id: UUID
    role: Literal["student", "guardian"]
    school: UUID
    learner_id: UUID
    age_band: AgeBand
    code: str


def portal_query(s, token):
    return one(
        s,
        """SELECT a.id,a.role,l.school,l.id learner_id,l.age_band,l.code FROM portal_session t
      JOIN portal_account a ON a.id=t.account_id JOIN learner_profile l ON l.id=a.learner_id
      JOIN organization o ON o.id=l.school WHERE t.digest=:d AND t.expires>now() AND a.active AND l.active
      AND l.consent_until>=:dte AND o.verified AND ((a.role='guardian')=(l.age_band='6-9'))""",
        d=digest(token),
        dte=today(),
    )


def portal_principal(s: DB, auth: Credentials) -> PortalPrincipal:
    require(auth, 401, "session_required")
    row = portal_query(s, auth.credentials)
    require(row, 401, "session_expired")
    return PortalPrincipal(**row)


Portal = Annotated[PortalPrincipal, Depends(portal_principal)]


def event_user(s: DB, auth: Credentials) -> Staff | PortalPrincipal:
    require(auth, 401, "session_required")
    row = portal_query(s, auth.credentials)
    if row:
        return PortalPrincipal(**row)
    staff = one(
        s,
        """SELECT u.id,username,admin FROM staff u JOIN staff_session t ON u.id=t.staff_id
        WHERE t.digest=:d AND u.active AND t.expires>now()""",
        d=digest(auth.credentials),
    )
    require(staff, 401, "session_expired")
    return Staff(**staff)


EventUser = Annotated[Staff | PortalPrincipal, Depends(event_user)]


@router.post("/portal/login")
def portal_login(s: DB, body: PortalCredentials) -> Token:
    throttle("portal:" + body.username)
    a = one(
        s,
        """SELECT a.id,a.password_hash FROM portal_account a JOIN learner_profile l ON l.id=a.learner_id
      JOIN organization o ON o.id=l.school WHERE a.username=:u AND a.active AND l.active AND l.consent_until>=:d
      AND o.verified AND ((a.role='guardian')=(l.age_band='6-9'))""",
        u=body.username,
        d=today(),
    )
    try:
        passwords.verify(a["password_hash"] if a else dummy, body.password.get_secret_value())
    except VerifyMismatchError:
        require(False, 401, "invalid_credentials")
    require(a, 401, "invalid_credentials")
    raw = secrets.token_urlsafe(32)
    t = one(
        s,
        "INSERT INTO portal_session VALUES(:d,:i,now()+interval '30 minutes') RETURNING expires",
        d=digest(raw),
        i=a["id"],
    )
    return Token(access_token=raw, expires_at=t["expires"])


@router.get("/portal/me")
def portal_me(user: Portal) -> PortalPrincipal:
    return user


@router.post("/portal/logout")
def portal_logout(s: DB, user: Portal, auth: Credentials) -> OK:
    execute(
        s,
        "DELETE FROM portal_session WHERE digest=:d AND account_id=:i",
        d=digest(auth.credentials),
        i=user.id,
    )
    return OK()


@router.post("/schools/{school_id}/learners/{learner_id}/reset")
def reset(s: DB, user: User, school_id: UUID, learner_id: UUID) -> LearnerEnrollment:
    require_focal(s, school_id, user.id)
    learner = one(
        s,
        "SELECT id,code,age_band,consent_basis,consent_until,active FROM learner_profile WHERE id=:i AND school=:o AND active AND consent_until>=:d FOR UPDATE",
        i=learner_id,
        o=school_id,
        d=today(),
    )
    require(learner, 404, "learner_not_found")
    password = secrets.token_urlsafe(24)
    account = one(
        s,
        "UPDATE portal_account SET password_hash=:p,active=true WHERE learner_id=:i RETURNING id,username,role",
        p=passwords.hash(password),
        i=learner_id,
    )
    require(account, 404, "account_not_found")
    execute(s, "DELETE FROM portal_session WHERE account_id=:i", i=account["id"])
    audit(s, user.id, "portal_credential_reset", learner_id)
    return LearnerEnrollment(
        **learner, password=password, username=account["username"], role=account["role"]
    )
