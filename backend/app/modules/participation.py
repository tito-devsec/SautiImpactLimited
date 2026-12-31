"""A matron can hand one consented learner a single operation, never a session."""

import secrets
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..common import DB, OK, Input, audit, require, today
from ..db import execute, one, rows
from . import menstrual, polls, voice
from .auth import digest
from .organizations import Matron, School
from .school_access import Learner, LearnerInput, check_consent, require_focal

router = APIRouter(prefix="/api/v1", tags=["Account-free participation"])
Activity = Literal["feedback", "vote", "pads"]


class LinkInput(Input):
    learner_id: UUID
    activity: Activity
    poll_id: UUID | None = None


class Grant(voice.AccessCode):
    expires: datetime


class ActivityInfo(BaseModel):
    activity: Activity
    options: list[polls.Category]


class Answer(voice.Ticket):
    category: polls.Category | None = None
    units: int | None = Field(default=None, strict=True, ge=1, le=30)


@router.post("/organizations/{org_id}/participants", status_code=201)
def participant(s: DB, staff: School, body: LearnerInput) -> Learner:
    require_focal(s, staff.org, staff.staff_id)
    check_consent(body)
    require(body.consent_basis == "school", 422, "school_consent_required")
    row = one(
        s,
        """INSERT INTO learner_profile(school,code,age_band,consent_basis,consent_until,created_by)
      VALUES(:o,:code,:age_band,:consent_basis,:consent_until,:u)
      RETURNING id,code,age_band,consent_basis,consent_until,active""",
        o=staff.org,
        code="SI-" + secrets.token_hex(8).upper(),
        u=staff.staff_id,
        **body.model_dump(exclude={"consent_confirmed"}),
    )
    audit(s, staff.staff_id, "participation_consent", row["id"])
    return Learner(**row)


@router.get("/organizations/{org_id}/participation-polls")
def available(s: DB, staff: Matron) -> list[polls.Poll]:
    require_focal(s, staff.org, staff.staff_id)
    return rows(
        s,
        """SELECT id,closes,options,true approved,false cancelled FROM priority_poll
      WHERE school=:o AND reviewer IS NOT NULL AND NOT cancelled AND closes>=:d
      ORDER BY closes,id LIMIT 50""",
        o=staff.org,
        d=today(),
    )


def open_poll(s, school, poll, learner):
    row = one(
        s,
        """SELECT options FROM priority_poll WHERE id=:p AND school=:o
       AND reviewer IS NOT NULL AND NOT cancelled AND closes>=:d
       AND NOT EXISTS(SELECT 1 FROM poll_claim WHERE poll=:p AND learner=:l)
       FOR UPDATE""",
        p=poll,
        o=school,
        d=today(),
        l=learner,
    )
    require(row, 409, "poll_unavailable")
    return row["options"]


@router.post("/organizations/{org_id}/participation-links", status_code=201)
def issue(s: DB, staff: Matron, body: LinkInput) -> Grant:
    require_focal(s, staff.org, staff.staff_id)
    person = menstrual.valid_learner(s, staff.org, body.learner_id)
    require(person["age_band"] in ("10-12", "13-19"), 403, "age_group_required")
    require((body.activity == "vote") == bool(body.poll_id), 422, "invalid_options")
    if body.poll_id:
        open_poll(s, staff.org, body.poll_id, body.learner_id)
    raw = secrets.token_urlsafe(32)
    execute(
        s,
        "DELETE FROM participation_link WHERE learner=:l AND activity=:a",
        l=body.learner_id,
        a=body.activity,
    )
    row = one(
        s,
        """INSERT INTO participation_link(digest,learner,issuer,activity,poll)
        VALUES(:k,:l,:u,:a,:p) RETURNING expires""",
        k=digest(raw),
        l=body.learner_id,
        u=staff.staff_id,
        a=body.activity,
        p=body.poll_id,
    )
    audit(s, staff.staff_id, "participation_link_issued", staff.org)
    return Grant(token=raw, **row)


def resolve(s, token):
    row = one(
        s,
        """SELECT g.learner,g.activity,g.poll,l.school FROM participation_link g
      JOIN learner_profile l ON l.id=g.learner JOIN organization o ON l.school=o.id
      JOIN membership m ON m.org=o.id AND m.staff_id=g.issuer
      JOIN school_focal f ON f.school=o.id AND f.staff_id=g.issuer JOIN staff u ON u.id=g.issuer
      WHERE g.digest=:k AND g.expires>now() AND o.verified AND o.kind='school'
      AND m.role='matron' AND u.active AND l.active AND l.consent_until>=:d
      AND l.consent_basis='school' AND l.age_band IN ('10-12','13-19')
      FOR UPDATE OF l""",
        k=digest(token),
        d=today(),
    )
    require(row, 404, "invalid_pass")
    choices = []
    if row["poll"]:
        choices = open_poll(s, row["school"], row["poll"], row["learner"])
    elif row["activity"] == "feedback":
        choices = ["water", "supplies", "access", "privacy", "learning"]
    return row, ActivityInfo(activity=row["activity"], options=choices)


@router.post("/participation/inspect")
def inspect(s: DB, body: voice.Ticket) -> ActivityInfo:
    return resolve(s, body.token)[1]


@router.post("/participation/submit")
def submit(s: DB, body: Answer) -> OK:
    row, info = resolve(s, body.token)
    require(
        execute(
            s,
            "DELETE FROM participation_link WHERE digest=:k AND expires>now()",
            k=digest(body.token),
        ).rowcount,
        404,
        "invalid_pass",
    )
    if info.activity == "pads":
        require(body.units and not body.category, 422, "invalid_input")
        menstrual.create(s, row["school"], row["learner"], body.units)
    else:
        require(body.category in info.options and body.units is None, 422, "invalid_options")
        if info.activity == "vote":
            require(
                execute(
                    s,
                    "INSERT INTO poll_claim(poll,learner) VALUES(:p,:l) ON CONFLICT DO NOTHING",
                    p=row["poll"],
                    l=row["learner"],
                ).rowcount,
                409,
                "poll_unavailable",
            )
            execute(
                s,
                """INSERT INTO poll_tally(poll,category,votes) VALUES(:p,:c,1)
               ON CONFLICT(poll,category) DO UPDATE SET votes=poll_tally.votes+1""",
                p=row["poll"],
                c=body.category,
            )
        else:
            execute(
                s,
                """INSERT INTO suggestion(org,category,receipt,week)
              VALUES(:o,:c,:k,date_trunc('week',CAST(:d AS date))::date)""",
                o=row["school"],
                c=body.category,
                k=digest(secrets.token_urlsafe(32)),
                d=today(),
            )
    return OK()
