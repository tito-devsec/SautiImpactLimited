from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import Field

from ..common import DB, ID, OK, Input, Units, audit, require, today
from ..db import execute, one, rows
from .inventory import Key, insert_movement, lock, once
from .organizations import Coordinator, Head, Matron, School, Scope, access

Safeguarding = Annotated[Scope, Depends(access("safeguarding"))]

router = APIRouter(prefix="/api/v1/organizations/{org_id}", tags=["Assistance"])


class PartnerSummary(ID):
    name: str
    district: str


ResourceKind = Literal[
    "pads",
    "workshop",
    "interpreters",
    "wheelchair_repair",
    "accessible_toilet",
    "transport",
    "braille_materials",
    "learning_kits",
    "hygiene_kits",
    "retention_support",
]


class Request(Input):
    kind: ResourceKind
    topic: Literal["supplies", "rights", "hygiene", "access"]
    units: Units
    due: date
    partners: list[UUID] = Field(min_length=1, max_length=10)
    community_id: UUID | None = None


class Need(ID):
    kind: ResourceKind
    topic: str
    units: int
    due: date
    approved: bool
    remaining: int
    cancelled: bool
    community_id: UUID | None = None


class Offer(Input):
    units: Units
    eta: date


class Pledge(Offer):
    id: UUID
    need_id: UUID
    received: int
    cancelled: bool
    cleared: bool


class Delivery(Input):
    units: Units
    reference: UUID


SUMMARY = """SELECT n.id,n.kind,n.units,n.topic,n.due,n.approved,n.cancelled,n.community_id,
 n.units-coalesce((SELECT sum(CASE WHEN eta>=:now AND NOT p.cancelled THEN p.units ELSE received END)
 FROM pledge p WHERE p.need_id=n.id),0) remaining FROM need n"""


@router.post("/needs", status_code=201)
def create_need(s: DB, staff: Matron, body: Request, key: Key) -> ID:
    def apply():
        require(body.due >= today(), 422, "past_due")
        if body.kind in ("pads", "workshop"):
            require((body.kind == "pads") == (body.topic == "supplies"), 422, "invalid_topic")
        else:
            require(body.topic in ("supplies", "access", "rights"), 422, "invalid_topic")
        if body.community_id:
            require(
                one(
                    s,
                    "SELECT 1 FROM school_community WHERE school=:o AND community_id=:i",
                    o=staff.org,
                    i=body.community_id,
                ),
                422,
                "community_not_verified",
            )
        require(body.kind != "workshop" or body.units == 1, 422, "one_visit_per_request")
        if body.kind != "workshop":
            existing = rows(
                s,
                SUMMARY + " WHERE school=:o AND kind=:kind AND NOT cancelled AND due>=:now",
                o=staff.org,
                kind=body.kind,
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
            """INSERT INTO need(school,creator,kind,topic,units,due,community_id) VALUES(:o,:u,:kind,:topic,:units,:due,:community_id)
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
        "UPDATE need SET approved=true WHERE school=:o AND id=:n AND creator<>:u AND NOT cancelled AND due>=:d",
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
    WHERE i.ngo=:o AND n.approved AND NOT n.cancelled AND o.verified AND n.due>=:now ORDER BY n.due,n.id""",
        o=staff.org,
        now=today(),
    )


@router.post("/opportunities/{need_id}/pledges", status_code=201)
def pledge(s: DB, staff: Coordinator, need_id: UUID, body: Offer, key: Key) -> ID:
    def apply():
        n = one(
            s,
            """SELECT n.id FROM need n JOIN invitation i ON n.id=i.need_id JOIN organization o ON o.id=n.school
          WHERE n.id=:n AND i.ngo=:o AND n.approved AND NOT n.cancelled AND o.verified AND n.due>=:d FOR UPDATE OF n""",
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
        "SELECT p.id,p.units,p.eta,p.received,p.need_id,p.cancelled,p.cleared_by IS NOT NULL cleared FROM pledge p JOIN need n ON n.id=p.need_id WHERE n.school=:o ORDER BY eta",
        o=staff.org,
    )


@router.get("/commitments")
def commitments(s: DB, staff: Coordinator) -> list[Pledge]:
    return rows(
        s,
        "SELECT id,units,eta,received,need_id,cancelled,cleared_by IS NOT NULL cleared FROM pledge WHERE ngo=:o ORDER BY eta",
        o=staff.org,
    )


@router.post("/pledges/{pledge_id}/receipts", status_code=201)
def receive(s: DB, staff: Matron, pledge_id: UUID, body: Delivery, key: Key) -> ID:
    def apply():
        p = one(
            s,
            """SELECT p.* FROM pledge p JOIN need n ON n.id=p.need_id
           WHERE p.id=:id AND n.school=:o AND n.kind='pads' AND NOT n.cancelled AND NOT p.cancelled AND EXISTS(SELECT 1 FROM organization WHERE id=p.ngo AND verified) FOR UPDATE OF n,p""",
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


@router.post("/pledges/{pledge_id}/resource-receipts", status_code=201)
def receive_resource(s: DB, staff: Head, pledge_id: UUID, body: Delivery, key: Key) -> ID:
    """Confirm institutional delivery, never a child-level record or pad movement."""

    def apply():
        p = one(
            s,
            """SELECT p.* FROM pledge p JOIN need n ON n.id=p.need_id
          JOIN organization o ON o.id=p.ngo AND o.verified
          WHERE p.id=:i AND n.school=:o AND n.kind NOT IN ('pads','workshop')
          AND n.approved AND NOT n.cancelled AND NOT p.cancelled FOR UPDATE OF n,p""",
            i=pledge_id,
            o=staff.org,
        )
        require(p, 404, "pledge_not_found")
        require(
            p["eta"] >= today() and p["received"] + body.units <= p["units"],
            409,
            "pledge_exceeded_or_expired",
        )
        receipt = one(
            s,
            """INSERT INTO resource_receipt(pledge_id,reference,units,confirmed_by)
          VALUES(:i,:ref,:q,:u) RETURNING id""",
            i=pledge_id,
            ref=body.reference,
            q=body.units,
            u=staff.staff_id,
        )
        execute(s, "UPDATE pledge SET received=received+:q WHERE id=:i", q=body.units, i=pledge_id)
        return ID(**receipt)

    return once(s, staff, key, "resource_receipt:" + str(pledge_id), body, apply)


@router.post("/visits/{pledge_id}/complete")
def complete_visit(s: DB, staff: Head, pledge_id: UUID) -> OK:
    result = execute(
        s,
        """UPDATE pledge p SET received=1 FROM need n WHERE p.need_id=n.id AND n.school=:o
     AND n.kind='workshop' AND NOT n.cancelled AND NOT p.cancelled AND p.cleared_by IS NOT NULL AND EXISTS(SELECT 1 FROM organization WHERE id=p.ngo AND verified) AND p.id=:p AND p.eta=:d AND p.received=0""",
        o=staff.org,
        p=pledge_id,
        d=today(),
    )
    require(result.rowcount, 409, "visit_unavailable")
    audit(s, staff.staff_id, "visit_completed", pledge_id)
    return OK()


class Clearance(Input):
    visitors_verified: Literal[True]
    staff_supervision: Literal[True]
    accessible_materials: Literal[True]
    no_child_identifiers: Literal[True]


class Reschedule(Input):
    eta: date


@router.get("/opportunities/{need_id}/school")
def invited_school(s: DB, staff: Coordinator, need_id: UUID) -> PartnerSummary:
    r = one(
        s,
        """SELECT o.id,o.name,o.district FROM organization o JOIN need n ON n.school=o.id JOIN invitation i ON n.id=i.need_id
      WHERE i.ngo=:ngo AND n.id=:n AND n.approved AND NOT n.cancelled AND n.due>=:d AND o.verified""",
        ngo=staff.org,
        n=need_id,
        d=today(),
    )
    require(r, 404, "need_unavailable")
    audit(s, staff.staff_id, "institution_shared", need_id)
    return PartnerSummary(**r)


@router.post("/needs/{need_id}/cancel")
def cancel_need(s: DB, staff: Head, need_id: UUID) -> OK:
    lock(s, staff)
    r = execute(
        s,
        "UPDATE need SET cancelled=true WHERE id=:i AND school=:o AND NOT cancelled",
        i=need_id,
        o=staff.org,
    )
    require(r.rowcount, 404, "need_unavailable")
    execute(
        s,
        "UPDATE pledge SET cancelled=true,cleared_by=NULL WHERE need_id=:i AND received<units",
        i=need_id,
    )
    audit(s, staff.staff_id, "need_cancelled", need_id)
    return OK()


@router.post("/commitments/{pledge_id}/cancel")
def cancel_pledge(s: DB, staff: Coordinator, pledge_id: UUID) -> OK:
    r = one(
        s,
        "SELECT n.id FROM need n JOIN pledge p ON p.need_id=n.id WHERE p.id=:i AND p.ngo=:o FOR UPDATE OF n",
        i=pledge_id,
        o=staff.org,
    )
    require(r, 404, "pledge_not_found")
    result = execute(
        s,
        "UPDATE pledge SET cancelled=true,cleared_by=NULL WHERE id=:i AND NOT cancelled AND received<units",
        i=pledge_id,
    )
    require(result.rowcount, 409, "pledge_unavailable")
    audit(s, staff.staff_id, "pledge_cancelled", pledge_id)
    return OK()


@router.put("/commitments/{pledge_id}/schedule")
def reschedule(s: DB, staff: Coordinator, pledge_id: UUID, body: Reschedule) -> OK:
    r = one(
        s,
        """SELECT p.*,n.due FROM pledge p JOIN need n ON p.need_id=n.id JOIN organization o ON o.id=n.school
      WHERE p.id=:i AND p.ngo=:o AND NOT p.cancelled AND NOT n.cancelled AND o.verified AND p.received<p.units FOR UPDATE OF n,p""",
        i=pledge_id,
        o=staff.org,
    )
    require(r, 404, "pledge_not_found")
    require(today() <= body.eta <= r["due"], 422, "invalid_eta")
    if r["eta"] < today():
        info = one(s, SUMMARY + " WHERE n.id=:n", n=r["need_id"], now=today())
        require(r["units"] - r["received"] <= info["remaining"], 409, "overallocated")
    execute(s, "UPDATE pledge SET eta=:d,cleared_by=NULL WHERE id=:i", d=body.eta, i=pledge_id)
    audit(s, staff.staff_id, "pledge_rescheduled", pledge_id)
    return OK()


@router.put("/visits/{pledge_id}/clearance")
def clear_visit(s: DB, staff: Safeguarding, pledge_id: UUID, body: Clearance) -> OK:
    r = execute(
        s,
        """UPDATE pledge p SET cleared_by=:u FROM need n WHERE p.need_id=n.id
    AND n.school=:o AND n.kind='workshop' AND NOT n.cancelled AND NOT p.cancelled AND p.id=:i AND p.eta>=:d AND p.received=0
    AND EXISTS(SELECT 1 FROM organization WHERE id=p.ngo AND verified)""",
        o=staff.org,
        i=pledge_id,
        d=today(),
        u=staff.staff_id,
    )
    require(r.rowcount, 409, "visit_unavailable")
    audit(s, staff.staff_id, "visit_cleared", pledge_id)
    return OK()
