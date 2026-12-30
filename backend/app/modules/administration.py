from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..common import DB, OK, audit, require
from ..db import execute, rows
from .auth import Admin

router = APIRouter(prefix="/api/v1/admin", tags=["Administration"])


class Event(BaseModel):
    id: int
    actor: UUID | None
    event: str
    object_id: UUID | None
    happened_at: datetime


@router.get("/audit")
def events(
    user: Admin, s: DB, limit: int = Query(50, ge=1, le=100), before: int | None = Query(None, gt=0)
) -> list[Event]:
    return rows(
        s,
        "SELECT * FROM audit WHERE cast(:b as bigint) IS NULL OR id<:b ORDER BY id DESC LIMIT :n",
        b=before,
        n=limit,
    )


@router.put("/staff/{staff_id}/active")
def suspend(staff_id: UUID, active: bool, user: Admin, s: DB) -> OK:
    require(user.id != staff_id, 403, "self_suspension")
    r = execute(
        s, "UPDATE staff SET active=:active WHERE id=:id AND NOT admin", active=active, id=staff_id
    )
    require(r.rowcount, 404, "staff_not_found")
    execute(s, "DELETE FROM staff_session WHERE staff_id=:i", i=staff_id)
    audit(s, user.id, "staff_enabled" if active else "staff_suspended", staff_id)
    return OK()
