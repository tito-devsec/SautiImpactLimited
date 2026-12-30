from datetime import date, datetime
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .db import db, execute

DB = Annotated[Session, Depends(db, scope="function")]
Units = Annotated[int, Field(strict=True, gt=0, le=1000000)]
Count = Annotated[int, Field(strict=True, ge=0, le=1000000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ID(BaseModel):
    id: UUID


class OK(BaseModel):
    ok: bool = True


def today() -> date:
    return datetime.now(ZoneInfo("Africa/Dar_es_Salaam")).date()


def require(condition, status: int, code: str):
    if not condition:
        raise HTTPException(status, code)


def audit(s, actor, event, obj=None):
    execute(
        s, "INSERT INTO audit(actor,event,object_id) VALUES (:a,:e,:o)", a=actor, e=event, o=obj
    )
