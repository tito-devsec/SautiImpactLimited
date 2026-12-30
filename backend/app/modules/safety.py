"""Confidential safeguarding cases; no automated diagnosis or emergency response promises."""

import secrets
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import Field, SecretStr

from ..common import DB, ID, OK, Input, audit, require, today
from ..crypto import staff_cipher
from ..db import execute, one, rows
from .auth import Admin, User, digest, throttle
from .school_access import Portal, focal, require_focal, verified_school

router = APIRouter(prefix="/api/v1", tags=["Confidential safeguarding"])
Category = Literal["bullying", "touching", "violence", "child_marriage_risk", "other"]
State = Literal["submitted", "acknowledged", "in_review", "referred", "resolved"]


class WelfareAssignment(Input):
    staff_id: UUID
    welfare_officer_verified: Literal[True]
    safeguarding_trained: Literal[True]


def welfare(s, school, staff):
    return one(
        s,
        """SELECT 1 FROM school_welfare w JOIN staff u ON u.id=w.staff_id JOIN organization o ON o.id=w.school
      WHERE w.school=:o AND w.staff_id=:u AND u.active AND NOT u.admin AND o.verified""",
        o=school,
        u=staff,
    )


def assigned_welfare(s, school):
    return one(
        s,
        "SELECT 1 FROM school_welfare w JOIN staff u ON u.id=w.staff_id WHERE w.school=:o AND u.active AND NOT u.admin",
        o=school,
    )


@router.put("/admin/schools/{school_id}/welfare")
def assign_welfare(s: DB, user: Admin, school_id: UUID, body: WelfareAssignment) -> OK:
    verified_school(s, school_id)
    require(
        body.staff_id != user.id and not focal(s, school_id, body.staff_id),
        403,
        "independent_officer_required",
    )
    require(
        one(s, "SELECT 1 FROM staff WHERE id=:u AND active AND NOT admin", u=body.staff_id),
        422,
        "invalid_officer",
    )
    require(
        not one(s, "SELECT 1 FROM stakeholder WHERE account=:u", u=body.staff_id),
        403,
        "stakeholder_only",
    )
    execute(
        s,
        """INSERT INTO school_welfare(school,staff_id,verified_by) VALUES(:o,:u,:a)
      ON CONFLICT(school) DO UPDATE SET staff_id=excluded.staff_id,verified_by=excluded.verified_by,verified_at=now()""",
        o=school_id,
        u=body.staff_id,
        a=user.id,
    )
    audit(s, user.id, "welfare_officer_verified", school_id)
    return OK()


def access_case(s, school, user):
    require(not user.admin, 403, "case_worker_required")
    teacher = bool(focal(s, school, user.id))
    officer = bool(welfare(s, school, user.id))
    require(teacher or officer, 403, "case_worker_required")
    return "welfare" if officer else "focal"


class CaseInput(Input):
    category: Category
    urgent: bool = False
    details: str = Field(default="", max_length=2000)


class StudentCaseInput(CaseInput):
    anonymous: bool = True


class TeacherCaseInput(CaseInput):
    learner_id: UUID
    disclosed_in_person: Literal[True]


class CaseStatus(ID):
    category: Category
    urgent: bool
    status: State
    created: datetime
    updated: datetime


class CaseReceipt(CaseStatus):
    receipt: str
    welfare_routing_pending: bool


def case_log(s, case_id, actor, action, status):
    execute(
        s,
        "INSERT INTO safeguarding_case_log(case_id,actor,action,status) VALUES(:i,:u,:a,:st)",
        i=case_id,
        u=actor,
        a=action,
        st=status,
    )


def create_case(s, school, body, learner_id=None, teacher=None):
    # Receipt is never placed in a URL, log, notification or another pupil's account.
    receipt = secrets.token_urlsafe(32)
    case = one(
        s,
        """INSERT INTO safeguarding_case(school,learner_id,created_by,source,anonymous,receipt_digest,category,urgent,detail_cipher)
      VALUES(:o,:l,:u,:source,:anonymous,:d,:category,:urgent,:details) RETURNING id,category,urgent,status,created,updated""",
        o=school,
        l=learner_id,
        u=teacher,
        source="teacher" if teacher else "student",
        anonymous=learner_id is None,
        d=digest(receipt),
        category=body.category,
        urgent=body.urgent,
        details=staff_cipher().encrypt(body.details.encode()),
    )
    case_log(s, case["id"], teacher, "submitted", "submitted")
    return CaseReceipt(
        **case, receipt=receipt, welfare_routing_pending=not assigned_welfare(s, school)
    )


@router.post("/safety/report", status_code=201)
def report(s: DB, user: Portal, body: StudentCaseInput) -> CaseReceipt:
    require(user.role == "student", 403, "student_required")
    throttle("safety:" + str(user.id))
    # Consent cannot be withdrawn simultaneously with submission.
    require(
        one(
            s,
            "SELECT 1 FROM learner_profile WHERE id=:i AND school=:o AND active AND consent_until>=:d FOR UPDATE",
            i=user.learner_id,
            o=user.school,
            d=today(),
        ),
        403,
        "consent_required",
    )
    return create_case(s, user.school, body, None if body.anonymous else user.learner_id)


@router.get("/safety/my")
def my_cases(s: DB, user: Portal) -> list[CaseStatus]:
    require(user.role == "student", 403, "student_required")
    return rows(
        s,
        "SELECT id,category,urgent,status,created,updated FROM safeguarding_case WHERE school=:o AND learner_id=:l AND source='student' ORDER BY created DESC LIMIT 100",
        o=user.school,
        l=user.learner_id,
    )


class ReceiptLookup(Input):
    receipt: SecretStr = Field(min_length=43, max_length=43)


@router.post("/safety/receipt")
def receipt_status(s: DB, user: Portal, body: ReceiptLookup) -> CaseStatus:
    require(user.role == "student", 403, "student_required")
    throttle("case-receipt:" + str(user.id))
    case = one(
        s,
        """SELECT id,category,urgent,status,created,updated FROM safeguarding_case WHERE school=:o AND receipt_digest=:r
      AND source='student' AND (anonymous OR learner_id=:l)""",
        o=user.school,
        r=digest(body.receipt.get_secret_value()),
        l=user.learner_id,
    )
    require(case, 404, "case_not_found")
    return CaseStatus(**case)


@router.post("/schools/{school_id}/safety/cases", status_code=201)
def teacher_report(s: DB, user: User, school_id: UUID, body: TeacherCaseInput) -> CaseReceipt:
    require_focal(s, school_id, user.id)
    require(
        one(
            s,
            "SELECT 1 FROM learner_profile WHERE id=:l AND school=:o AND age_band='6-9' AND active AND consent_until>=:d FOR UPDATE",
            l=body.learner_id,
            o=school_id,
            d=today(),
        ),
        404,
        "learner_not_found",
    )
    return create_case(s, school_id, body, body.learner_id, user.id)


class CaseSummary(CaseStatus):
    anonymous: bool
    source: Literal["student", "teacher"]
    learner_code: str | None
    welfare_routing_pending: bool


class CaseDetail(CaseSummary):
    details: str
    can_resolve: bool


class CaseLog(Input):
    action: str
    status: State
    happened_at: datetime


@router.get("/schools/{school_id}/safety/cases")
def case_list(
    s: DB,
    user: User,
    school_id: UUID,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[CaseSummary]:
    access_case(s, school_id, user)
    audit(s, user.id, "safeguarding_inbox_accessed", school_id)
    pending = not assigned_welfare(s, school_id)
    return [
        CaseSummary(**r, welfare_routing_pending=pending)
        for r in rows(
            s,
            """SELECT c.id,c.category,c.urgent,c.status,c.created,c.updated,c.anonymous,c.source,
      l.code learner_code FROM safeguarding_case c LEFT JOIN learner_profile l ON c.learner_id=l.id AND l.school=c.school
      WHERE c.school=:o ORDER BY (c.status='resolved'),c.urgent DESC,c.created DESC LIMIT :n OFFSET :p""",
            o=school_id,
            n=limit,
            p=offset,
        )
    ]


@router.get("/schools/{school_id}/safety/cases/{case_id}")
def detail(s: DB, user: User, school_id: UUID, case_id: UUID) -> CaseDetail:
    role = access_case(s, school_id, user)
    case = one(
        s,
        """SELECT c.id,c.category,c.urgent,c.status,c.created,c.updated,c.anonymous,c.source,c.detail_cipher,
      l.code learner_code FROM safeguarding_case c LEFT JOIN learner_profile l ON l.id=c.learner_id AND l.school=c.school
      WHERE c.id=:i AND c.school=:o""",
        i=case_id,
        o=school_id,
    )
    require(case, 404, "case_not_found")
    audit(s, user.id, "safeguarding_case_accessed", case_id)
    data = dict(case)
    encrypted = data.pop("detail_cipher")
    return CaseDetail(
        **data,
        details=staff_cipher().decrypt(bytes(encrypted)).decode(),
        welfare_routing_pending=not assigned_welfare(s, school_id),
        can_resolve=role == "welfare",
    )


@router.get("/schools/{school_id}/safety/cases/{case_id}/audit")
def history(s: DB, user: User, school_id: UUID, case_id: UUID) -> list[CaseLog]:
    access_case(s, school_id, user)
    require(
        one(s, "SELECT 1 FROM safeguarding_case WHERE id=:i AND school=:o", i=case_id, o=school_id),
        404,
        "case_not_found",
    )
    audit(s, user.id, "safeguarding_case_history_accessed", case_id)
    return rows(
        s,
        "SELECT action,status,happened_at FROM safeguarding_case_log WHERE case_id=:i ORDER BY id DESC LIMIT 100",
        i=case_id,
    )


class CaseDecision(Input):
    status: Literal["acknowledged", "in_review", "referred", "resolved"]


@router.put("/schools/{school_id}/safety/cases/{case_id}/status")
def change_status(
    s: DB, user: User, school_id: UUID, case_id: UUID, body: CaseDecision
) -> CaseStatus:
    role = access_case(s, school_id, user)
    case = one(
        s,
        "SELECT id,category,urgent,status,created,updated FROM safeguarding_case WHERE id=:i AND school=:o FOR UPDATE",
        i=case_id,
        o=school_id,
    )
    require(case, 404, "case_not_found")
    require(body.status != "resolved" or role == "welfare", 403, "welfare_resolution_required")
    if case["status"] == body.status:
        return CaseStatus(**case)
    transitions = {
        "submitted": {"acknowledged", "referred"},
        "acknowledged": {"in_review", "referred"},
        "in_review": {"referred", "resolved"},
        "referred": {"in_review", "resolved"},
        "resolved": set(),
    }
    require(body.status in transitions[case["status"]], 409, "invalid_case_transition")
    result = one(
        s,
        "UPDATE safeguarding_case SET status=:st,updated=now() WHERE id=:i AND school=:o RETURNING id,category,urgent,status,created,updated",
        st=body.status,
        i=case_id,
        o=school_id,
    )
    case_log(s, case_id, user.id, "status_changed", body.status)
    audit(s, user.id, "safeguarding_status_changed", case_id)
    return CaseStatus(**result)
