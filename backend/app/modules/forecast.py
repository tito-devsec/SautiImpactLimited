from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..common import DB, today
from ..db import rows
from ..planning import Day, Plan, plan
from .inventory import balance
from .organizations import School

router = APIRouter(prefix="/api/v1/organizations/{org_id}/inventory", tags=["Forecast"])


class Review(BaseModel):
    state: Literal["review"]
    reason: Literal["incomplete_history", "zero_observed_demand", "stale_history"]


class Estimate(BaseModel):
    state: Literal["estimate"]
    daily: float
    coverage: int
    gross_gap: int
    uncovered: int
    alert: bool
    provisional: bool


@router.get("/forecast")
def forecast(
    s: DB,
    staff: School,
    horizon: int = Query(14, ge=1, le=90),
    lead: int = Query(5, ge=0, le=90),
    buffer: int = Query(2, ge=0, le=30),
) -> Estimate | Review:
    current = balance(s, staff.org)
    end = current.last_close
    if not end or end < today() - timedelta(days=1):
        return Review(state="review", reason="stale_history")
    data = rows(
        s,
        """SELECT d.day,d.open,d.unmet,coalesce(sum(m.units),0) issued
        FROM day_close d LEFT JOIN movement m ON m.org=d.org AND m.day=d.day AND m.kind='issue'
        WHERE d.org=:o GROUP BY d.org,d.day ORDER BY d.day DESC LIMIT 120""",
        o=staff.org,
    )
    dates = {row["day"]: row for row in data}
    start = max(min(dates), end - timedelta(days=119))
    series = []
    for n in range((end - start).days + 1):
        day = start + timedelta(days=n)
        series.append(
            Day(**dates[day], complete=True)
            if day in dates
            else Day(day=day, issued=0, unmet=0, open=True, complete=False)
        )
    scheduled = sum(
        r["pending"]
        for r in rows(
            s,
            """SELECT p.units-p.received pending FROM pledge p JOIN need n ON n.id=p.need_id WHERE n.school=:o AND n.kind='pads' AND p.eta BETWEEN :now AND :end""",
            o=staff.org,
            now=today(),
            end=today() + timedelta(days=horizon - 1),
        )
    )
    return plan(
        Plan(
            stock=current.stock,
            scheduled=scheduled,
            days=series,
            horizon=horizon,
            lead=lead,
            buffer=buffer,
        )
    )
