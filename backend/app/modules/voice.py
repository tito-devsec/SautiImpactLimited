import secrets
from datetime import date, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..common import DB, Input, audit, require, today
from ..db import execute, one, rows
from .auth import digest
from .organizations import Educator, Scope, access

router = APIRouter(prefix="/api/v1", tags=["Student voice"])
Responder = Annotated[Scope, Depends(access("safeguarding", "head"))]
Secret = Annotated[str, Field(min_length=42, max_length=64)]


class AccessCode(BaseModel):
    token: str


class Ticket(Input):
    token: Secret


class Feedback(Ticket):
    category: Literal["water", "supplies", "access", "privacy", "learning"]


class Status(Input):
    stage: Literal["received", "reviewed", "planned", "resolved", "reopened"]
    action: Literal["pending", "access_check", "replenish", "repair", "lesson", "privacy_review"]


class Item(Status):
    id: UUID
    week: date
    category: str


@router.post("/organizations/{org_id}/passes", status_code=201)
def create_pass(s: DB, staff: Educator) -> AccessCode:
    token = secrets.token_urlsafe(32)
    execute(
        s,
        "INSERT INTO kiosk_pass VALUES(:k,:o,now()+interval '15 minutes')",
        k=digest(token),
        o=staff.org,
    )
    return AccessCode(token=token)


@router.post("/voice", status_code=201)
def submit(s: DB, body: Feedback) -> AccessCode:
    p = one(
        s,
        """DELETE FROM kiosk_pass WHERE digest=:k AND expires>now()
      AND EXISTS(SELECT 1 FROM organization WHERE id=kiosk_pass.org AND verified) RETURNING org""",
        k=digest(body.token),
    )
    require(p, 404, "invalid_pass")
    token = secrets.token_urlsafe(32)
    execute(
        s,
        "INSERT INTO suggestion(org,category,receipt,week) VALUES(:o,:c,:k,:w)",
        o=p["org"],
        c=body.category,
        k=digest(token),
        w=today() - timedelta(days=today().weekday()),
    )
    return AccessCode(token=token)


@router.post("/voice/status")
def lookup(s: DB, body: Ticket) -> Status:
    r = one(s, "SELECT stage,action FROM suggestion WHERE receipt=:k", k=digest(body.token))
    require(r, 404, "receipt_unknown")
    return Status(**r)


@router.get("/organizations/{org_id}/voice")
def inbox(s: DB, staff: Responder) -> list[Item]:
    return rows(
        s,
        "SELECT id,category,stage,action,week FROM suggestion WHERE org=:o ORDER BY week DESC,id",
        o=staff.org,
    )


@router.put("/organizations/{org_id}/voice/{item_id}")
def respond(s: DB, staff: Responder, item_id: UUID, body: Status) -> Status:
    require(body.stage != "resolved" or body.action != "pending", 422, "action_required")
    r = execute(
        s,
        "UPDATE suggestion SET stage=:stage,action=:action WHERE id=:i AND org=:o",
        o=staff.org,
        i=item_id,
        **body.model_dump(),
    )
    require(r.rowcount, 404, "item_unknown")
    audit(s, staff.staff_id, "voice_" + body.stage, item_id)
    return body


class VoiceTrend(BaseModel):
    category: str
    reports: int
    weeks_reported: int


class TrendAnalysis(BaseModel):
    recurring: list[VoiceTrend]
    model: Literal["aggregate-frequency", "isolation-forest-v1"]
    unusual_week: bool | None
    weeks: int


@router.get("/organizations/{org_id}/voice/trends")
def trends(s: DB, staff: Responder) -> TrendAnalysis:
    """Only school-level, structured suggestions. No free text or individual profiles."""
    from sklearn.ensemble import IsolationForest

    categories = ["water", "supplies", "access", "privacy", "learning"]
    end = today() - timedelta(days=today().weekday())
    start = end - timedelta(weeks=12)
    data = rows(
        s,
        """SELECT week,category,count(*) total FROM suggestion
        WHERE org=:o AND week>=:start AND week<:end GROUP BY week,category""",
        o=staff.org,
        start=start,
        end=end,
    )
    counts = {(r["week"], r["category"]): r["total"] for r in data}
    matrix = [
        [counts.get((start + timedelta(weeks=i), cat), 0) for cat in categories] for i in range(12)
    ]
    active = [v for v in matrix if sum(v) >= 5]
    recurring = [
        VoiceTrend(
            category=cat,
            reports=sum(v[j] for v in matrix),
            weeks_reported=sum(v[j] >= 5 for v in matrix),
        )
        for j, cat in enumerate(categories)
        if sum(v[j] >= 5 for v in matrix) >= 2
    ]
    recurring.sort(key=lambda x: (-x.reports, x.category))
    # Train only on past complete weeks; do not treat zero submissions as zero need.
    if len(active) < 8 or sum(matrix[-1]) < 5:
        return TrendAnalysis(
            recurring=recurring, model="aggregate-frequency", unusual_week=None, weeks=len(active)
        )
    model = IsolationForest(n_estimators=64, contamination="auto", random_state=42)
    model.fit([v for v in matrix[:-1] if sum(v) >= 5])
    return TrendAnalysis(
        recurring=recurring,
        model="isolation-forest-v1",
        unusual_week=bool(model.predict([matrix[-1]])[0] == -1),
        weeks=len(active),
    )
