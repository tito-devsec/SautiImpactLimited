"""Synchronize approved, non-sensitive teaching totals only."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy.exc import IntegrityError

from ..common import DB, Input, require
from .education import Batch, record
from .organizations import Educator

router = APIRouter(prefix="/api/v1/organizations/{org_id}/sync", tags=["Offline synchronization"])


class Command(Input):
    key: UUID
    created_at: AwareDatetime
    assessment: Batch


class Upload(Input):
    actor: UUID
    organization: UUID
    commands: list[Command] = Field(min_length=1, max_length=25)


class Result(BaseModel):
    acknowledged: list[UUID]
    conflicts: list[UUID]
    expired: list[UUID]
    server_time: datetime


@router.post("")
def sync(body: Upload, s: DB, staff: Educator) -> Result:
    """Remove only acknowledged commands. An expired or conflicting key requires review."""
    require(body.actor == staff.staff_id and body.organization == staff.org, 403, "scope_changed")
    require(len({c.key for c in body.commands}) == len(body.commands), 422, "duplicate_key")
    now = datetime.now(timezone.utc)
    result = Result(acknowledged=[], conflicts=[], expired=[], server_time=now)
    for cmd in body.commands:
        if not now - timedelta(hours=48) <= cmd.created_at <= now + timedelta(minutes=5):
            result.expired.append(cmd.key)
            continue
        try:
            with s.begin_nested():
                record(s, staff, cmd.assessment, cmd.key)
        except HTTPException as exc:
            if exc.status_code != 409:
                raise
            result.conflicts.append(cmd.key)
        except IntegrityError:
            result.conflicts.append(cmd.key)
        else:
            result.acknowledged.append(cmd.key)
    return result
