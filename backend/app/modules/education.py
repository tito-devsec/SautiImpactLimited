from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import model_validator

from ..common import DB, Count, Input
from ..db import execute, rows
from .inventory import Key, once
from .organizations import Educator

router = APIRouter(prefix="/api/v1/organizations/{org_id}/assessments", tags=["Learning gaps"])


class Batch(Input):
    batch: UUID
    phase: Literal["baseline", "post", "followup"]
    topic: Literal["hygiene", "access", "disposal", "rights"]
    attempted: Count
    correct: Count
    skipped: Count

    @model_validator(mode="after")
    def valid(self):
        if self.correct > self.attempted:
            raise ValueError("Invalid count")
        return self


class Gap(Batch):
    gap_pct: float | None
    review: bool


def evaluate(body):
    pct = 100 * (body.attempted - body.correct) / body.attempted if body.attempted else None
    return Gap(
        **body.model_dump(),
        gap_pct=round(pct, 1) if pct is not None else None,
        review=bool(body.attempted >= 20 and pct >= 30),
    )


def record(s, staff, body, key):
    def apply():
        execute(
            s,
            "INSERT INTO assessment VALUES(:o,:batch,:topic,:phase,:attempted,:correct,:skipped)",
            o=staff.org,
            **body.model_dump(),
        )
        return evaluate(body)

    return once(s, staff, key, "assessment", body, apply)


@router.post("", status_code=201)
def assess(s: DB, staff: Educator, body: Batch, key: Key) -> Gap:
    return record(s, staff, body, key)


@router.get("")
def gaps(s: DB, staff: Educator) -> list[Gap]:
    return [
        evaluate(Batch(**r))
        for r in rows(
            s,
            "SELECT batch,topic,phase,attempted,correct,skipped FROM assessment WHERE org=:o ORDER BY topic,batch,phase",
            o=staff.org,
        )
    ]
