"""Kura Yetu: non-sensitive school priority polling. No stored individual ballot."""

import secrets
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import Field

from ..common import DB, ID, OK, Input, audit, require, today
from ..db import execute, one, rows
from .auth import digest
from .organizations import Educator, Head
from .school_access import Portal
from .voice import AccessCode, Secret

router = APIRouter(prefix="/api/v1", tags=["Sauti Yangu polls"])
Category = Literal["water", "supplies", "access", "privacy", "learning"]


class PollInput(Input):
    closes: date
    options: list[Category] = Field(min_length=2, max_length=5)


class Poll(ID):
    closes: date
    options: list[Category]
    approved: bool
    cancelled: bool


@router.post("/organizations/{org_id}/polls", status_code=201)
def create(s: DB, staff: Educator, body: PollInput) -> ID:
    require(today() <= body.closes <= today() + timedelta(days=30), 422, "invalid_date")
    require(len(set(body.options)) == len(body.options), 422, "invalid_options")
    row = one(
        s,
        """INSERT INTO priority_poll(school,creator,closes,options)
                 VALUES(:o,:u,:closes,:options) RETURNING id""",
        o=staff.org,
        u=staff.staff_id,
        **body.model_dump(),
    )
    audit(s, staff.staff_id, "poll_created", row["id"])
    return ID(**row)


@router.get("/organizations/{org_id}/polls")
def school_polls(s: DB, staff: Educator) -> list[Poll]:
    return rows(
        s,
        """SELECT id,closes,options,reviewer IS NOT NULL approved,cancelled
        FROM priority_poll WHERE school=:o ORDER BY closes DESC,id LIMIT 50""",
        o=staff.org,
    )


@router.post("/organizations/{org_id}/polls/{poll_id}/approve")
def approve(s: DB, staff: Head, poll_id: UUID) -> OK:
    require(
        execute(
            s,
            """UPDATE priority_poll SET reviewer=:u WHERE school=:o AND id=:i
        AND reviewer IS NULL AND creator<>:u AND NOT cancelled AND closes>=:d""",
            o=staff.org,
            u=staff.staff_id,
            i=poll_id,
            d=today(),
        ).rowcount,
        409,
        "poll_unavailable",
    )
    audit(s, staff.staff_id, "poll_approved", poll_id)
    return OK()


@router.post("/organizations/{org_id}/polls/{poll_id}/close")
def close(s: DB, staff: Head, poll_id: UUID) -> OK:
    require(
        execute(
            s,
            "UPDATE priority_poll SET cancelled=true WHERE school=:o AND id=:i AND NOT cancelled",
            o=staff.org,
            i=poll_id,
        ).rowcount,
        404,
        "poll_unavailable",
    )
    execute(s, "DELETE FROM poll_ticket WHERE poll=:i", i=poll_id)
    audit(s, staff.staff_id, "poll_closed", poll_id)
    return OK()


class ActivePoll(Poll):
    ticket_issued: bool


@router.get("/voice/polls")
def active(s: DB, user: Portal) -> list[ActivePoll]:
    require(user.role == "student", 403, "student_required")
    return rows(
        s,
        """SELECT p.id,p.closes,p.options,true approved,false cancelled,
        EXISTS(SELECT 1 FROM poll_claim c WHERE c.poll=p.id AND c.learner=:l) ticket_issued
        FROM priority_poll p WHERE p.school=:o AND p.reviewer IS NOT NULL AND NOT p.cancelled
        AND p.closes>=:d ORDER BY p.closes,p.id LIMIT 50""",
        o=user.school,
        l=user.learner_id,
        d=today(),
    )


@router.post("/voice/polls/{poll_id}/ticket", status_code=201)
def ticket(s: DB, user: Portal, poll_id: UUID) -> AccessCode:
    require(user.role == "student", 403, "student_required")
    p = one(
        s,
        """SELECT id FROM priority_poll WHERE id=:i AND school=:o AND reviewer IS NOT NULL
        AND NOT cancelled AND closes>=:d FOR UPDATE""",
        i=poll_id,
        o=user.school,
        d=today(),
    )
    require(p, 404, "poll_unavailable")
    require(
        execute(
            s,
            """INSERT INTO poll_claim(poll,learner) VALUES(:p,:l)
        ON CONFLICT DO NOTHING""",
            p=poll_id,
            l=user.learner_id,
        ).rowcount,
        409,
        "ticket_already_issued",
    )
    raw = secrets.token_urlsafe(32)
    # No reference between eligibility claim and token; no per-ballot row.
    execute(
        s,
        "INSERT INTO poll_ticket VALUES(:k,:p,now()+interval '15 minutes')",
        k=digest(raw),
        p=poll_id,
    )
    return AccessCode(token=raw)


class Ballot(Input):
    token: Secret
    category: Category


@router.post("/voice/ballot")
def vote(s: DB, body: Ballot) -> OK:
    token = one(
        s, "SELECT poll FROM poll_ticket WHERE digest=:k AND expires>now()", k=digest(body.token)
    )
    require(token, 404, "invalid_pass")
    p = one(
        s,
        """SELECT p.options FROM priority_poll p JOIN organization o ON o.id=p.school AND o.verified
        WHERE p.id=:i AND p.reviewer IS NOT NULL AND NOT p.cancelled AND p.closes>=:d
        FOR UPDATE OF p""",
        i=token["poll"],
        d=today(),
    )
    require(p, 404, "poll_unavailable")
    require(body.category in p["options"], 422, "invalid_options")
    require(
        execute(
            s, "DELETE FROM poll_ticket WHERE digest=:k AND expires>now()", k=digest(body.token)
        ).rowcount,
        404,
        "invalid_pass",
    )
    execute(
        s,
        """INSERT INTO poll_tally(poll,category,votes) VALUES(:p,:c,1)
        ON CONFLICT(poll,category) DO UPDATE SET votes=poll_tally.votes+1""",
        p=token["poll"],
        c=body.category,
    )
    return OK()


class PollResult(Input):
    category: Category
    votes: int


@router.get("/organizations/{org_id}/polls/{poll_id}/results")
def results(s: DB, staff: Educator, poll_id: UUID) -> list[PollResult]:
    p = one(
        s,
        "SELECT closes,cancelled,reviewer FROM priority_poll WHERE school=:o AND id=:i",
        o=staff.org,
        i=poll_id,
    )
    require(p, 404, "poll_unavailable")
    require(p["reviewer"] and (p["cancelled"] or p["closes"] < today()), 409, "poll_open")
    # No live tallies, no small counts, no denominator for inferring suppressed categories.
    return rows(
        s,
        "SELECT category,votes FROM poll_tally WHERE poll=:i AND votes>=5 ORDER BY votes DESC,category",
        i=poll_id,
    )
