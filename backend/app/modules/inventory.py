import json
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query
from pydantic import BaseModel

from ..common import DB, OK, Count, Input, Units, audit, require, today
from ..db import execute, one, rows
from .auth import digest
from .organizations import Matron, School

router = APIRouter(prefix="/api/v1/organizations/{org_id}/inventory", tags=["Inventory"])
Key = Annotated[UUID, Header(alias="Idempotency-Key")]


class Movement(Input):
    day: date
    kind: Literal["opening", "issue", "loss"]
    units: Units


class Entry(BaseModel):
    id: UUID
    day: date
    kind: Literal["opening", "issue", "loss", "receipt"]
    units: int


class Balance(BaseModel):
    stock: int
    version: int
    last_close: date | None


class Close(Input):
    day: date
    open: bool
    unmet: Count


def balance(s, org):
    return Balance(
        **one(
            s,
            """SELECT coalesce(sum(case when kind in ('issue','loss') then -units else units end),0) stock,
        count(*) version,(SELECT max(day) FROM day_close WHERE org=:o) last_close FROM movement WHERE org=:o""",
            o=org,
        )
    )


def lock(s, scope):
    one(s, "SELECT id FROM organization WHERE id=:org FOR UPDATE", org=scope.org)


def once(s, scope, key, op, body, fn):
    lock(s, scope)
    params = dict(o=scope.org, u=scope.staff_id, k=key)
    fingerprint = digest(op + body.model_dump_json())
    old = one(s, "SELECT * FROM command WHERE org=:o AND actor=:u AND key=:k", **params)
    if old:
        require(old["digest"] == fingerprint, 409, "key_reused")
        return old["response"]
    response = fn()
    execute(
        s,
        "INSERT INTO command(org,actor,key,operation,digest,response) VALUES(:o,:u,:k,:op,:d,cast(:r as jsonb))",
        **params,
        op=op,
        d=fingerprint,
        r=json.dumps(response.model_dump(mode="json")),
    )
    audit(s, scope.staff_id, op, scope.org)
    return response


def check_day(s, org, day):
    require(day <= today(), 422, "future_day")
    last = one(s, "SELECT max(day) last FROM day_close WHERE org=:o", o=org)["last"]
    require(not last or last < day, 409, "day_already_closed")


def insert_movement(s, scope, day, kind, units):
    check_day(s, scope.org, day)
    last = one(s, "SELECT max(day) last FROM movement WHERE org=:o", o=scope.org)["last"]
    require(not last or day >= last, 409, "out_of_order")
    if kind in ("issue", "loss"):
        require(balance(s, scope.org).stock >= units, 409, "insufficient_stock")
    if kind == "opening":
        require(not last, 409, "opening_already_recorded")
    return one(
        s,
        """INSERT INTO movement(org,actor,day,kind,units)
        VALUES(:o,:u,:day,:kind,:units) RETURNING id""",
        o=scope.org,
        u=scope.staff_id,
        day=day,
        kind=kind,
        units=units,
    )["id"]


@router.post("/movements", status_code=201)
def record(s: DB, staff: Matron, body: Movement, key: Key) -> Balance:
    def apply():
        insert_movement(s, staff, **body.model_dump())
        return balance(s, staff.org)

    return once(s, staff, key, "movement", body, apply)


@router.get("/balance")
def current(s: DB, staff: School) -> Balance:
    return balance(s, staff.org)


@router.get("/movements")
def history(
    s: DB, staff: School, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[Entry]:
    return rows(
        s,
        "SELECT id,day,kind,units FROM movement WHERE org=:o ORDER BY created DESC,id LIMIT :n OFFSET :off",
        o=staff.org,
        n=limit,
        off=offset,
    )


@router.post("/close-day")
def close_day(s: DB, staff: Matron, body: Close, key: Key) -> OK:
    def apply():
        check_day(s, staff.org, body.day)
        if not body.open:
            require(
                not body.unmet
                and not one(
                    s,
                    "SELECT 1 FROM movement WHERE org=:o AND day=:day AND kind='issue' LIMIT 1",
                    o=staff.org,
                    day=body.day,
                ),
                409,
                "closed_with_demand",
            )
        execute(
            s,
            "INSERT INTO day_close VALUES(:o,:day,:open,:unmet)",
            o=staff.org,
            **body.model_dump(),
        )
        return OK()

    return once(s, staff, key, "day_close", body, apply)
