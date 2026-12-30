"""Private pad support: a focal teacher issues stock exactly once; no individual public analytics."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from pydantic import Field

from ..common import DB, ID, Input, audit, require, today
from ..db import execute, one, rows
from .auth import User
from .inventory import Balance, balance, insert_movement
from .organizations import Scope
from .school_access import Portal, require_focal

router = APIRouter(prefix="/api/v1", tags=["Private menstrual support"])
State = Literal["pending", "approved", "fulfilled", "declined", "cancelled"]


class PadRequestInput(Input):
    units: int = Field(strict=True, ge=1, le=30)


class TeacherPadRequest(PadRequestInput):
    learner_id: UUID


class PadRequestView(ID):
    units: int
    status: State
    created: datetime
    updated: datetime


class TeacherPadRequestView(PadRequestView):
    learner_code: str
    age_band: Literal["6-9", "10-12", "13-19"]


class PadDecision(Input):
    status: Literal["approved", "fulfilled", "declined", "cancelled"]


def valid_learner(s, school, learner, age=None):
    person = one(
        s,
        "SELECT id,age_band FROM learner_profile WHERE id=:i AND school=:o AND active AND consent_until>=:d FOR UPDATE",
        i=learner,
        o=school,
        d=today(),
    )
    require(person, 404, "learner_not_found")
    require(age is None or person["age_band"] == age, 403, "age_group_required")
    return person


def create(s, school, learner, units, teacher=None):
    prior = one(
        s,
        "SELECT id FROM pad_request WHERE learner_id=:l AND school=:o AND status IN ('pending','approved')",
        l=learner,
        o=school,
    )
    require(not prior, 409, "open_pad_request")
    return PadRequestView(
        **one(
            s,
            "INSERT INTO pad_request(school,learner_id,requested_by,units) VALUES(:o,:l,:u,:n) RETURNING id,units,status,created,updated",
            o=school,
            l=learner,
            u=teacher,
            n=units,
        )
    )


@router.post("/menstrual/my", status_code=201)
def student_request(s: DB, user: Portal, body: PadRequestInput) -> PadRequestView:
    require(user.role == "student", 403, "student_required")
    valid_learner(s, user.school, user.learner_id, user.age_band)
    return create(s, user.school, user.learner_id, body.units)


@router.get("/menstrual/my")
def student_requests(s: DB, user: Portal) -> list[PadRequestView]:
    require(user.role == "student", 403, "student_required")
    return rows(
        s,
        "SELECT id,units,status,created,updated FROM pad_request WHERE learner_id=:l AND school=:o ORDER BY created DESC LIMIT 100",
        l=user.learner_id,
        o=user.school,
    )


@router.post("/menstrual/my/{request_id}/cancel")
def student_cancel(s: DB, user: Portal, request_id: UUID) -> PadRequestView:
    require(user.role == "student", 403, "student_required")
    valid_learner(s, user.school, user.learner_id, user.age_band)
    r = one(
        s,
        "UPDATE pad_request SET status='cancelled',updated=now() WHERE id=:i AND learner_id=:l AND school=:o AND status IN ('pending','approved') RETURNING id,units,status,created,updated",
        i=request_id,
        l=user.learner_id,
        o=user.school,
    )
    require(r, 404, "pad_request_unavailable")
    return PadRequestView(**r)


@router.post("/schools/{school_id}/menstrual/requests", status_code=201)
def teacher_request(s: DB, user: User, school_id: UUID, body: TeacherPadRequest) -> PadRequestView:
    require_focal(s, school_id, user.id)
    valid_learner(s, school_id, body.learner_id, "6-9")
    r = create(s, school_id, body.learner_id, body.units, user.id)
    audit(s, user.id, "pad_request_teacher_created", r.id)
    return r


@router.get("/schools/{school_id}/menstrual/requests")
def teacher_requests(
    s: DB,
    user: User,
    school_id: UUID,
    limit: int = Query(100, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[TeacherPadRequestView]:
    require_focal(s, school_id, user.id)
    audit(s, user.id, "private_pad_requests_viewed", school_id)
    return rows(
        s,
        """SELECT p.id,p.units,p.status,p.created,p.updated,l.code learner_code,l.age_band FROM pad_request p
      JOIN learner_profile l ON l.id=p.learner_id WHERE p.school=:o AND l.school=:o AND l.active AND l.consent_until>=:d
      ORDER BY p.created DESC,p.id LIMIT :n OFFSET :off""",
        o=school_id,
        d=today(),
        n=limit,
        off=offset,
    )


def stock_scope(s, school, user):
    require_focal(s, school, user.id)
    execute(s, "SELECT set_config('app.org',:o,true)", o=str(school))
    return Scope(org=school, staff_id=user.id, role="teacher")


@router.get("/schools/{school_id}/menstrual/stock")
def stock(s: DB, user: User, school_id: UUID) -> Balance:
    stock_scope(s, school_id, user)
    return balance(s, school_id)


@router.put("/schools/{school_id}/menstrual/requests/{request_id}")
def decision(
    s: DB, user: User, school_id: UUID, request_id: UUID, body: PadDecision
) -> PadRequestView:
    scope = stock_scope(s, school_id, user)
    # Use the same organization lock as the existing inventory ledger.
    one(s, "SELECT id FROM organization WHERE id=:o FOR UPDATE", o=school_id)
    request = one(
        s, "SELECT learner_id FROM pad_request WHERE id=:i AND school=:o", i=request_id, o=school_id
    )
    require(request, 404, "pad_request_not_found")
    valid_learner(s, school_id, request["learner_id"])
    r = one(
        s,
        "SELECT id,units,status,created,updated FROM pad_request WHERE id=:i AND school=:o FOR UPDATE",
        i=request_id,
        o=school_id,
    )
    if r["status"] == body.status:
        return PadRequestView(**r)
    require(r["status"] in ("pending", "approved"), 409, "pad_request_closed")
    require(
        body.status != "fulfilled" or r["status"] == "approved",
        409,
        "pad_request_approval_required",
    )
    require(body.status != "approved" or r["status"] == "pending", 409, "invalid_pad_state")
    movement = None
    if body.status == "fulfilled":
        movement = insert_movement(s, scope, today(), "issue", r["units"])
    result = one(
        s,
        """UPDATE pad_request SET status=:st,updated=now(),movement_id=:m,
      fulfilled_at=CASE WHEN :st='fulfilled' THEN now() ELSE NULL END WHERE id=:i AND school=:o
      RETURNING id,units,status,created,updated""",
        st=body.status,
        m=movement,
        i=request_id,
        o=school_id,
    )
    audit(s, user.id, "pad_request_" + body.status, request_id)
    return PadRequestView(**result)


class MonthlyPadReport(Input):
    month: date
    requests: int
    requested_units: int
    fulfilled_requests: int
    fulfilled_units: int
    pending_requests: int


@router.get("/schools/{school_id}/menstrual/monthly")
def monthly(s: DB, user: User, school_id: UUID, month: date) -> MonthlyPadReport:
    require_focal(s, school_id, user.id)
    require(month.day == 1 and month <= today(), 422, "invalid_month")
    # Separate received and fulfilled calendar month counters; no learner identifiers.
    r = one(
        s,
        """SELECT count(*) FILTER (WHERE created>=:start AND created<:end) requests,
      coalesce(sum(units) FILTER(WHERE created>=:start AND created<:end),0) requested_units,
      count(*) FILTER(WHERE fulfilled_at>=:start AND fulfilled_at<:end) fulfilled_requests,
      coalesce(sum(units) FILTER(WHERE fulfilled_at>=:start AND fulfilled_at<:end),0) fulfilled_units,
      count(*) FILTER(WHERE created>=:start AND created<:end AND status IN ('pending','approved')) pending_requests
      FROM pad_request WHERE school=:o""",
        o=school_id,
        start=datetime(month.year, month.month, 1, tzinfo=ZoneInfo("Africa/Dar_es_Salaam")),
        end=datetime(
            month.year + (month.month == 12),
            1 if month.month == 12 else month.month + 1,
            1,
            tzinfo=ZoneInfo("Africa/Dar_es_Salaam"),
        ),
    )
    return MonthlyPadReport(month=month, **r)
