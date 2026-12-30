from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from ..common import DB, ID, Input, audit, require, today
from ..db import execute, one
from .auth import Admin

router = APIRouter(prefix="/api/v1/sms", tags=["SMS simulation"])


class Enrollment(Input):
    endpoint: UUID
    topic: Literal["MTOTOHAKI", "HEDHIELIMU"]
    proof: UUID
    expiry: date


class Action(Input):
    command: Literal["ACHA", "STOP", "PAUSE", "CONFIRM"]


class State(ID):
    state: Literal["pending", "active", "revoked", "paused"]


class Preview(BaseModel):
    simulated: int


@router.post("/subscriptions", status_code=201)
def enroll(body: Enrollment, user: Admin, s: DB) -> State:
    """Register synthetic UUID references only. No phone numbers or carrier sends."""
    require(body.expiry > today(), 422, "expired")
    r = one(
        s,
        """INSERT INTO subscription(endpoint,topic,proof,expiry,creator)
        VALUES(:endpoint,:topic,:proof,:expiry,:u) RETURNING id,state""",
        **body.model_dump(),
        u=user.id,
    )
    audit(s, user.id, "subscription_created", r["id"])
    return State(**r)


@router.post("/subscriptions/{subscription_id}/commands")
def change(subscription_id: UUID, body: Action, user: Admin, s: DB) -> State:
    r = one(s, "SELECT * FROM subscription WHERE id=:id FOR UPDATE", id=subscription_id)
    require(r, 404, "subscription_unknown")
    if body.command in {"ACHA", "STOP"}:
        state = "revoked"
    else:
        require(r["state"] != "revoked" and r["expiry"] >= today(), 409, "new_consent_required")
        if body.command == "CONFIRM":
            require(r["creator"] != user.id, 403, "second_reviewer_required")
        state = "active" if body.command == "CONFIRM" else "paused"
    execute(s, "UPDATE subscription SET state=:v WHERE id=:i", v=state, i=subscription_id)
    if state != "active":
        execute(
            s,
            "UPDATE sms_slot SET state='cancelled' WHERE subscription=:i AND state='simulated'",
            i=subscription_id,
        )
    audit(s, user.id, "subscription_" + state, subscription_id)
    return State(id=subscription_id, state=state)


@router.post("/simulate")
def simulate(user: Admin, s: DB) -> Preview:
    """Reserve one test slot per active endpoint and Dar es Salaam date. Sends nothing."""
    result = execute(
        s,
        """INSERT INTO sms_slot(subscription,day,state)
        SELECT id,:d,'simulated' FROM subscription WHERE state='active' AND expiry>=:d
        ORDER BY id FOR UPDATE ON CONFLICT DO NOTHING""",
        d=today(),
    )
    return Preview(simulated=result.rowcount)
