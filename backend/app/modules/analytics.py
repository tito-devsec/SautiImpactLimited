from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from ..common import DB, today
from ..db import one
from .inventory import Balance, balance
from .organizations import Coordinator, Head

router = APIRouter(prefix="/api/v1", tags=["Impact"])


class Public(BaseModel):
    as_of: datetime
    approved_cards: int
    outcome_status: Literal["unpublished"] = "unpublished"
    outcomes: None = None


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
    return Public(as_of=datetime.now(timezone.utc), approved_cards=r["total"])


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
