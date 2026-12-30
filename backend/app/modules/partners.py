from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import Field

from ..common import DB, ID, OK, Input, Units, audit, require, today
from ..db import execute, one, rows
from .inventory import Key, insert_movement, once
from .organizations import Coordinator, Head, Matron, School

router = APIRouter(prefix="/api/v1/organizations/{org_id}", tags=["Assistance"])


class PartnerSummary(ID):
    name: str
    district: str


class Request(Input):
    kind: Literal["pads", "workshop"]
    topic: Literal["supplies", "rights", "hygiene", "access"]
    units: Units
    due: date
    partners: list[UUID] = Field(min_length=1, max_length=10)


class Need(ID):
    kind: Literal["pads", "workshop"]
    topic: str
    units: int
    due: date
    approved: bool
    remaining: int


class Offer(Input):
    units: Units
    eta: date


class Pledge(Offer):
    id: UUID
    need_id: UUID
    received: int


class Delivery(Input):
    units: Units
    reference: UUID


SUMMARY = """SELECT n.id,n.kind,n.units,n.topic,n.due,n.approved,
 n.units-coalesce((SELECT sum(CASE WHEN eta>=:now THEN p.units ELSE received END)
 FROM pledge p WHERE p.need_id=n.id),0) remaining FROM need n"""


@router.post("/needs", status_code=201)
def create_need(s: DB, staff: Matron, body: Request, key: Key) -> ID:
    def apply():
        require(body.due >= today(), 422, "past_due")
        require((body.kind == "pads") == (body.topic == "supplies"), 422, "invalid_topic")
        require(body.kind != "workshop" or body.units == 1, 422, "one_visit_per_request")
        if body.kind == "pads":
            existing = rows(
                s,
                SUMMARY + " WHERE school=:o AND kind='pads' AND due>=:now",
                o=staff.org,
                now=today(),
            )
            require(
                not existing
                or all(
                    one(
                        s,
                        "SELECT coalesce(sum(received),0) total FROM pledge WHERE need_id=:n",
                        n=r["id"],
                    )["total"]
                    == r["units"]
                    for r in existing
                ),
                409,
                "open_request",
            )
        n = one(
            s,
            """INSERT INTO need(school,creator,kind,topic,units,due) VALUES(:o,:u,:kind,:topic,:units,:due)
            RETURNING id""",
            o=staff.org,
            u=staff.staff_id,
            **body.model_dump(exclude={"partners"}),
        )
        for partner in set(body.partners):
            require(
                one(
                    s,
                    "SELECT id FROM organization WHERE id=:i AND verified AND kind='ngo'",
                    i=partner,
                ),
                422,
                "invalid_partner",
            )
            execute(s, "INSERT INTO invitation VALUES(:n,:p)", n=n["id"], p=partner)
        return ID(**n)

    return once(s, staff, key, "need", body, apply)


@router.get("/partners")
def partners(s: DB, staff: School) -> list[PartnerSummary]:
    return rows(
        s,
        """SELECT p.id,p.name,p.district FROM organization p JOIN organization me ON me.id=:o
       WHERE p.verified AND p.kind='ngo' AND p.district=me.district ORDER BY p.id""",
        o=staff.org,
    )


@router.post("/needs/{need_id}/approve")
def approve(s: DB, staff: Head, need_id: UUID) -> OK:
    r = execute(
        s,
        "UPDATE need SET approved=true WHERE school=:o AND id=:n AND creator<>:u AND due>=:d",
        o=staff.org,
        n=need_id,
        u=staff.staff_id,
        d=today(),
    )
    require(r.rowcount, 404, "need_unavailable")
    audit(s, staff.staff_id, "approved", need_id)
    return OK()


@router.get("/needs")
def school_needs(s: DB, staff: School) -> list[Need]:
    return rows(
        s, SUMMARY + " WHERE n.school=:o ORDER BY n.due DESC,n.id", o=staff.org, now=today()
    )


@router.get("/opportunities")
def opportunities(s: DB, staff: Coordinator) -> list[Need]:
    return rows(
        s,
        SUMMARY
        + """ JOIN invitation i ON n.id=i.need_id JOIN organization o ON o.id=n.school
    WHERE i.ngo=:o AND n.approved AND o.verified AND n.due>=:now ORDER BY n.due,n.id""",
        o=staff.org,
        now=today(),
    )


@router.post("/opportunities/{need_id}/pledges", status_code=201)
def pledge(s: DB, staff: Coordinator, need_id: UUID, body: Offer, key: Key) -> ID:
    def apply():
        n = one(
            s,
            """SELECT n.id FROM need n JOIN invitation i ON n.id=i.need_id JOIN organization o ON o.id=n.school
          WHERE n.id=:n AND i.ngo=:o AND n.approved AND o.verified AND n.due>=:d FOR UPDATE OF n""",
            n=need_id,
            o=staff.org,
            d=today(),
        )
        require(n, 404, "need_unavailable")
        info = one(s, SUMMARY + " WHERE n.id=:n", n=need_id, now=today())
        require(today() <= body.eta <= info["due"], 422, "invalid_eta")
        require(body.units <= info["remaining"], 409, "overallocated")
        return ID(
            **one(
                s,
                """INSERT INTO pledge(need_id,ngo,units,eta) VALUES(:n,:o,:units,:eta) RETURNING id""",
                n=need_id,
                o=staff.org,
                **body.model_dump(),
            )
        )

    return once(s, staff, key, "pledge:" + str(need_id), body, apply)


@router.get("/pledges")
def school_pledges(s: DB, staff: School) -> list[Pledge]:
    return rows(
        s,
        "SELECT p.id,p.units,p.eta,p.received,p.need_id FROM pledge p JOIN need n ON n.id=p.need_id WHERE n.school=:o ORDER BY eta",
        o=staff.org,
    )


@router.get("/commitments")
def commitments(s: DB, staff: Coordinator) -> list[Pledge]:
    return rows(
        s, "SELECT id,units,eta,received,need_id FROM pledge WHERE ngo=:o ORDER BY eta", o=staff.org
    )


@router.post("/pledges/{pledge_id}/receipts", status_code=201)
def receive(s: DB, staff: Matron, pledge_id: UUID, body: Delivery, key: Key) -> ID:
    def apply():
        p = one(
            s,
            """SELECT p.* FROM pledge p JOIN need n ON n.id=p.need_id
           WHERE p.id=:id AND n.school=:o AND n.kind='pads' FOR UPDATE OF n,p""",
            id=pledge_id,
            o=staff.org,
        )
        require(p, 404, "pledge_not_found")
        require(
            p["eta"] >= today() and p["received"] + body.units <= p["units"],
            409,
            "pledge_exceeded_or_expired",
        )
        movement = insert_movement(s, staff, today(), "receipt", body.units)
        execute(
            s, "INSERT INTO receipt VALUES(:m,:id,:r)", m=movement, id=pledge_id, r=body.reference
        )
        execute(
            s, "UPDATE pledge SET received=received+:q WHERE id=:id", q=body.units, id=pledge_id
        )
        return ID(id=movement)

    return once(s, staff, key, "receipt:" + str(pledge_id), body, apply)


@router.post("/visits/{pledge_id}/complete")
def complete_visit(s: DB, staff: Head, pledge_id: UUID) -> OK:
    result = execute(
        s,
        """UPDATE pledge p SET received=1 FROM need n WHERE p.need_id=n.id AND n.school=:o
     AND n.kind='workshop' AND p.id=:p AND p.eta=:d AND p.received=0""",
        o=staff.org,
        p=pledge_id,
        d=today(),
    )
    require(result.rowcount, 409, "visit_unavailable")
    audit(s, staff.staff_id, "visit_completed", pledge_id)
    return OK()
