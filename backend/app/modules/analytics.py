from datetime import date, datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from ..common import DB, ID, OK, audit, require, today
from ..db import execute, one
from .auth import Admin
from .inventory import Balance, balance
from .organizations import Coordinator, Head

router = APIRouter(prefix="/api/v1", tags=["Impact"])


class Outcomes(BaseModel):
    pads_delivered_at_least: int
    published_at: datetime


class Public(BaseModel):
    as_of: datetime
    approved_cards: int
    outcome_status: Literal["unpublished", "reviewed"] = "unpublished"
    outcomes: Outcomes | None = None


class Overview(BaseModel):
    inventory: Balance
    open_days: int
    days_with_unmet_demand: int
    verified_pads: int


class PartnerImpact(BaseModel):
    confirmed_pads: int
    completed_visits: int


@router.get("/public/impact")
def public(s: DB) -> Public:
    """Live content availability. Withhold school and participation outcomes."""
    r = one(
        s,
        "SELECT count(*) total FROM lesson WHERE reviewer IS NOT NULL AND valid_until>=:d",
        d=today(),
    )
    published = one(
        s,
        "SELECT pads_band,published FROM impact_release WHERE reviewer IS NOT NULL ORDER BY quarter DESC LIMIT 1",
    )
    return Public(
        as_of=datetime.now(timezone.utc),
        approved_cards=r["total"],
        outcome_status="reviewed" if published else "unpublished",
        outcomes=Outcomes(
            pads_delivered_at_least=published["pads_band"], published_at=published["published"]
        )
        if published
        else None,
    )


@router.get("/organizations/{org_id}/impact/school")
def school(s: DB, staff: Head) -> Overview:
    a = one(
        s,
        """SELECT count(*) open_days,count(*) FILTER (WHERE unmet>0) days_with_unmet_demand,
       (SELECT coalesce(sum(units),0) FROM movement WHERE org=:o AND kind='receipt') verified_pads
       FROM day_close WHERE org=:o AND open""",
        o=staff.org,
    )
    return Overview(inventory=balance(s, staff.org), **a)


@router.get("/organizations/{org_id}/impact/partner")
def partner(s: DB, staff: Coordinator) -> PartnerImpact:
    return PartnerImpact(
        **one(
            s,
            """SELECT coalesce(sum(received) FILTER(WHERE kind='pads'),0) confirmed_pads,
      count(*) FILTER(WHERE kind='workshop' AND received=1) completed_visits
      FROM pledge p JOIN need n ON n.id=p.need_id WHERE ngo=:o""",
            o=staff.org,
        )
    )


class Draft(ID):
    quarter: date
    pads_band: int


@router.post("/admin/impact/drafts", status_code=201)
def draft(s: DB, admin: Admin) -> Draft:
    """One cumulative release per quarter; no institution-level or child counts."""
    day = today()
    quarter = day.replace(month=((day.month - 1) // 3) * 3 + 1, day=1)
    execute(s, "SELECT pg_advisory_xact_lock(734220)")
    aggregate = one(
        s,
        """WITH school AS (
      SELECT n.school,sum(p.received) units FROM pledge p JOIN need n ON n.id=p.need_id
      JOIN organization o ON o.id=n.school WHERE n.kind='pads' AND o.verified GROUP BY n.school)
      SELECT count(*) n,coalesce(sum(units),0) total,coalesce(min(units),0) smallest,coalesce(max(units),0) largest FROM school WHERE units>0""",
    )
    total = aggregate["total"]
    require(
        aggregate["n"] >= 3
        and aggregate["smallest"] >= 10
        and total >= 100
        and aggregate["largest"] * 2 <= total,
        409,
        "disclosure_threshold",
    )
    band = total // 100 * 100
    prior = one(
        s,
        "SELECT pads_band FROM impact_release WHERE published IS NOT NULL ORDER BY quarter DESC LIMIT 1",
    )
    require(not prior or band >= prior["pads_band"] + 100, 409, "insufficient_change")
    r = one(
        s,
        "INSERT INTO impact_release(quarter,pads_band,creator) VALUES(:q,:b,:u) RETURNING id,quarter,pads_band",
        q=quarter,
        b=band,
        u=admin.id,
    )
    audit(s, admin.id, "impact_drafted", r["id"])
    return Draft(**r)


@router.post("/admin/impact/drafts/{draft_id}/publish")
def publish(s: DB, admin: Admin, draft_id: UUID) -> OK:
    r = execute(
        s,
        "UPDATE impact_release SET reviewer=:u,published=now() WHERE id=:i AND reviewer IS NULL AND creator<>:u",
        i=draft_id,
        u=admin.id,
    )
    require(r.rowcount, 409, "release_unavailable")
    audit(s, admin.id, "impact_published", draft_id)
    return OK()
