"""Aggregate inputs only. All days belong to one school and one SKU."""

from datetime import date, timedelta
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

Count = Annotated[int, Field(strict=True, ge=0, le=1_000_000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Day(Input):
    day: date
    issued: Count
    unmet: Count
    open: StrictBool
    complete: StrictBool


class Plan(Input):
    stock: int = Field(ge=0)
    scheduled: Count
    days: list[Day] = Field(min_length=1, max_length=120)
    horizon: int = Field(14, strict=True, ge=1, le=90)
    lead: int = Field(5, strict=True, ge=0, le=90)
    buffer: int = Field(2, strict=True, ge=0, le=30)

    @model_validator(mode="after")
    def calendar(self):
        if any(b.day - a.day != timedelta(days=1) for a, b in zip(self.days, self.days[1:])):
            raise ValueError("Include each calendar date in order")
        if any(not x.open and (x.issued or x.unmet) for x in self.days):
            raise ValueError(
                "Closed days cannot have demand. Mark unknown days open and incomplete."
            )
        return self


def plan(i: Plan):
    days = [d for d in i.days if d.open][-28:]
    n = len(days)
    if n < 7 or any(not d.complete for d in days):
        return dict(state="review", reason="incomplete_history")
    # Use integer arithmetic through rounding to avoid floating-point over-ordering.
    num = sum(j * (d.issued + d.unmet) for j, d in enumerate(days, 1))
    den = n * (n + 1) // 2
    if not num:
        return dict(state="review", reason="zero_observed_demand")
    gap = max(0, (num * i.horizon + den - 1) // den - i.stock)
    return dict(
        state="estimate",
        daily=num / den,
        coverage=i.stock * den // num,
        gross_gap=gap,
        uncovered=max(0, gap - i.scheduled),
        alert=i.stock * den <= num * (i.lead + i.buffer),
        provisional=n < 28,
    )


def outstanding(approved: int, received: int, active_unreceived: int):
    if min(approved, received, active_unreceived) < 0:
        raise ValueError("Negative units")
    return max(0, approved - received - active_unreceived)


def safe_rate(correct: int, attempted: int, distinct_lower_bound: int, schools: int):
    """Only a suppression guard. A separate disclosure review is still required."""
    if not 0 <= correct <= attempted:
        raise ValueError("Bad denominator")
    if min(distinct_lower_bound, correct, attempted - correct) < 10 or schools < 3:
        return None
    return round(100 * correct / attempted)


class Assessment(Input):
    attempted: Count
    correct: Count
    skipped: Count

    @model_validator(mode="after")
    def check(self):
        if self.correct > self.attempted:
            raise ValueError("Correct exceeds attempted")
        return self


class Series(Input):
    demand: list[Count] = Field(min_length=42, max_length=366)


def backtest(series: Series):
    """Seven one-step folds on consecutive complete SERVICE days. No promotion."""
    y = series.demand

    def features(t):
        return [y[t - 1], y[t - 7], sum(y[t - 7 : t]) / 7]

    baseline, candidate = [], []
    for t in range(len(y) - 7, len(y)):
        baseline.append(sum(j * v for j, v in enumerate(y[t - 28 : t], 1)) / 406)
        model = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
        model.fit([features(j) for j in range(7, t)], y[7:t])
        candidate.append(max(0.0, float(model.predict([features(t)])[0])))
    return dict(
        folds=7,
        horizon=1,
        baseline_mae=float(mean_absolute_error(y[-7:], baseline)),
        ridge_mae=float(mean_absolute_error(y[-7:], candidate)),
        auto_promote=False,
    )
