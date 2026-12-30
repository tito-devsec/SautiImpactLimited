"""Institution-only inbox and independently verified operational email contact."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import Field

from ..common import DB, ID, OK, Input, audit, require
from ..crypto import staff_cipher
from ..db import execute, one, rows
from .auth import Admin
from .organizations import Scope, access

router = APIRouter(prefix="/api/v1", tags=["Institution notifications"])
Owner = Annotated[Scope, Depends(access("head", "coordinator"))]
Kind = Literal[
    "need_approved",
    "pledge_added",
    "delivery_due",
    "visit_due",
    "delivery_overdue",
    "need_cancelled",
    "pledge_cancelled",
    "pledge_completed",
]


class Notice(ID):
    kind: Kind
    object_id: UUID
    created: datetime
    acknowledged: datetime | None
    email_state: str


class Address(Input):
    # ASCII mailbox only; no display names, multiple recipients, URLs or header characters.
    email: str = Field(
        pattern=r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$",
        max_length=254,
    )


class MailStatus(Input):
    configured: bool
    enabled: bool


@router.put("/organizations/{org_id}/notification-email")
def propose_email(s: DB, staff: Owner, body: Address) -> MailStatus:
    execute(
        s,
        """INSERT INTO organization_mail(org,address_cipher,creator) VALUES(:o,:a,:u)
    ON CONFLICT(org) DO UPDATE SET address_cipher=excluded.address_cipher,creator=excluded.creator,reviewer=NULL,enabled=false""",
        o=staff.org,
        a=staff_cipher().encrypt(body.email.encode()),
        u=staff.staff_id,
    )
    audit(s, staff.staff_id, "institution_email_proposed", staff.org)
    return MailStatus(configured=True, enabled=False)


@router.get("/organizations/{org_id}/notification-email")
def mail_status(s: DB, staff: Owner) -> MailStatus:
    row = one(s, "SELECT enabled FROM organization_mail WHERE org=:o", o=staff.org)
    return MailStatus(configured=bool(row), enabled=bool(row and row["enabled"]))


@router.put("/admin/organizations/{org_id}/notification-email")
def verify_email(s: DB, staff: Admin, org_id: UUID, body: Address) -> MailStatus:
    """Admin compares the independently verified adult organization's address; it is never returned."""
    row = one(
        s,
        "SELECT m.* FROM organization_mail m JOIN organization o ON o.id=m.org WHERE m.org=:o AND o.verified FOR UPDATE OF m",
        o=org_id,
    )
    require(row and row["creator"] != staff.id, 409, "review_unavailable")
    require(
        staff_cipher().decrypt(bytes(row["address_cipher"])).decode() == body.email,
        409,
        "address_mismatch",
    )
    execute(
        s,
        "UPDATE organization_mail SET enabled=true,reviewer=:u WHERE org=:o",
        u=staff.id,
        o=org_id,
    )
    audit(s, staff.id, "institution_email_verified", org_id)
    return MailStatus(configured=True, enabled=True)


@router.delete("/organizations/{org_id}/notification-email")
def disable_email(s: DB, staff: Owner) -> OK:
    execute(s, "UPDATE organization_mail SET enabled=false,reviewer=NULL WHERE org=:o", o=staff.org)
    audit(s, staff.staff_id, "institution_email_disabled", staff.org)
    return OK()


@router.get("/organizations/{org_id}/notifications")
def inbox(
    s: DB, staff: Owner, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[Notice]:
    return rows(
        s,
        "SELECT id,kind,object_id,created,acknowledged,email_state FROM notification WHERE org=:o ORDER BY created DESC,id LIMIT :n OFFSET :off",
        o=staff.org,
        n=limit,
        off=offset,
    )


@router.put("/organizations/{org_id}/notifications/{notice_id}/acknowledge")
def acknowledge(s: DB, staff: Owner, notice_id: UUID) -> OK:
    r = execute(
        s,
        "UPDATE notification SET acknowledged=coalesce(acknowledged,now()) WHERE org=:o AND id=:i",
        o=staff.org,
        i=notice_id,
    )
    require(r.rowcount, 404, "notice_not_found")
    return OK()
