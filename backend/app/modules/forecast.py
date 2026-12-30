from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..common import DB, today
from ..db import one, rows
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
    service_days: int
    scheduled: int
    early_gap: int
    estimated_need_by: date | None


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
    arrivals = rows(
        s,
        """SELECT p.eta,p.units-p.received pending FROM pledge p JOIN need n ON n.id=p.need_id JOIN organization o ON o.id=p.ngo WHERE n.school=:o AND n.kind='pads' AND NOT n.cancelled AND NOT p.cancelled AND o.verified AND p.eta BETWEEN :now AND :end""",
        o=staff.org,
        now=today(),
        end=today() + timedelta(days=horizon - 1),
    )
    overrides = {
        r["day"]: r["open"]
        for r in rows(
            s,
            "SELECT day,open FROM service_calendar WHERE org=:o AND day>=:d",
            o=staff.org,
            d=today(),
        )
    }
    mode = one(s, "SELECT mode FROM organization WHERE id=:o", o=staff.org)["mode"]
    dates = [today() + timedelta(days=n) for n in range(horizon)]
    service = [d for d in dates if overrides.get(d, mode != "day" or d.weekday() < 5)]
    scheduled = sum(r["pending"] for r in arrivals)
    result = plan(
        Plan(
            stock=current.stock,
            scheduled=scheduled,
            days=series,
            horizon=max(1, len(service)),
            lead=lead,
            buffer=buffer,
        )
    )
    if result["state"] != "estimate":
        return result
    from math import ceil

    demand = 0
    received = 0
    early = 0
    required = None
    for d in dates:
        received += sum(r["pending"] for r in arrivals if r["eta"] == d)
        if d in service:
            demand += 1
            gap = max(0, ceil(result["daily"] * demand - 1e-9) - current.stock - received)
            if gap and required is None:
                required = d
            early = max(early, gap)
    if not service:
        result.update(gross_gap=0, uncovered=0)
    result.update(
        service_days=len(service), scheduled=scheduled, early_gap=early, estimated_need_by=required
    )
    result["alert"] = result["alert"] or early > 0
    return result


class Experiment(BaseModel):
    observations: int
    holdout: int
    baseline_mae: float
    ridge_mae: float
    candidate_improves: bool
    projection: list[int]
    model: Literal["ridge-lag-v1"]
    auto_promote: Literal[False]


@router.get("/forecast/evaluation")
def evaluate_candidate(
    s: DB, staff: School, horizon: int = Query(7, ge=1, le=14)
) -> Experiment | Review:
    """Evaluate only verified complete aggregate service days. No individual learner prediction."""
    from ..model_eval import evaluate

    data = rows(
        s,
        """SELECT d.day,d.open,d.unmet,coalesce(sum(m.units),0) issued
      FROM day_close d LEFT JOIN movement m ON m.org=d.org AND m.day=d.day AND m.kind='issue'
      WHERE d.org=:o GROUP BY d.org,d.day ORDER BY d.day DESC LIMIT 366""",
        o=staff.org,
    )
    if not data or data[0]["day"] < today() - timedelta(days=1):
        return Review(state="review", reason="stale_history")
    recent = []
    for i, r in enumerate(data):
        if r["day"] != data[0]["day"] - timedelta(days=i):
            break  # never bridge an unknown date
        if r["open"]:
            recent.append(r["issued"] + r["unmet"])
    if len(recent) < 56:
        return Review(state="review", reason="incomplete_history")
    if not any(recent):
        return Review(state="review", reason="zero_observed_demand")
    return Experiment(**evaluate(list(reversed(recent)), horizon))
