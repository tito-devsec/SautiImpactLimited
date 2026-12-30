import json
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import AnyUrl, Field, field_validator

from ..common import DB, ID, OK, Input, audit, require, today
from ..db import execute, one, rows
from .auth import Admin

router = APIRouter(prefix="/api/v1", tags=["Reviewed lessons"])
Audience = Literal["10-13", "14-17", "18-24"]
Language = Literal["sw", "en"]
Topic = Literal["rights", "hygiene"]


class Media(Input):
    format: Literal["audio", "sign_tz", "icon", "captions", "transcript"]
    path: str = Field(pattern=r"^/media/[A-Za-z0-9_-]+\.[a-z0-9]+$")
    sha256: str = Field(pattern="^[a-f0-9]{64}$")
    size: int = Field(gt=0, le=50000000)


class Lesson(Input):
    title: str = Field(min_length=3, max_length=180)
    body: str = Field(min_length=5, max_length=4000)
    topic: Topic
    audience: Audience
    locale: Language
    source: str = Field(max_length=512)
    section: str | None = Field(default=None, max_length=90)
    valid_until: date
    media: list[Media] = Field(max_length=10, default_factory=list)

    @field_validator("source")
    @classmethod
    def https_only(cls, v):
        url = AnyUrl(v)
        if url.scheme != "https" or not url.host or url.username or url.password:
            raise ValueError("Public HTTPS sources only")
        return v


class Card(Lesson):
    id: UUID


class Search(Input):
    locale: Language = "sw"
    audience: Audience
    query: str = Field(min_length=2, max_length=120)


@router.post("/lessons", status_code=201)
def draft(body: Lesson, s: DB, admin: Admin) -> ID:
    require(body.topic != "rights" or (body.section or "").strip(), 422, "missing_section")
    require(body.valid_until >= today(), 422, "expired")
    return ID(
        **one(
            s,
            """INSERT INTO lesson(title,body,locale,topic,audience,source,section,valid_until,media,author)
    VALUES(:title,:body,:locale,:topic,:audience,:source,:section,:valid_until,cast(:assets as jsonb),:user) RETURNING id""",
            **body.model_dump(exclude={"media"}),
            assets=json.dumps(body.model_dump(mode="json")["media"]),
            user=admin.id,
        )
    )


FIELDS = "id,title,body,locale,topic,audience,source,section,valid_until,media"


@router.get("/lessons/pending")
def pending(s: DB, admin: Admin) -> list[Card]:
    return rows(
        s, "SELECT " + FIELDS + " FROM lesson WHERE reviewer IS NULL ORDER BY valid_until,id"
    )


@router.put("/lessons/{lesson_id}/approval")
def review(lesson_id: UUID, approved: bool, s: DB, admin: Admin) -> OK:
    r = execute(
        s,
        """UPDATE lesson SET reviewer=:reviewer WHERE id=:id AND
        (NOT :approved OR (author<>:u AND valid_until>=:d))""",
        id=lesson_id,
        reviewer=admin.id if approved else None,
        approved=approved,
        u=admin.id,
        d=today(),
    )
    require(r.rowcount, 409, "review_unavailable")
    audit(s, admin.id, "publish" if approved else "withdraw", lesson_id)
    return OK()


@router.get("/packs/{locale}")
def pack(locale: Language, audience: Audience, s: DB, topic: Topic | None = None) -> list[Card]:
    return rows(
        s,
        "SELECT "
        + FIELDS
        + """ FROM lesson WHERE reviewer IS NOT NULL AND valid_until>=:d
    AND locale=:l AND audience=:a AND (cast(:t as text) IS NULL OR topic=:t) ORDER BY id""",
        l=locale,
        a=audience,
        t=topic,
        d=today(),
    )


@router.post("/rights/search")
def search(s: DB, body: Search) -> list[Card]:
    """Return at most three current, reviewed cards for the selected audience."""
    q = body.query.strip().casefold()
    require(len(q) >= 2, 422, "short_query")
    return [
        x
        for x in pack(body.locale, body.audience, s, "rights")
        if q in (x["title"] + " " + x["body"]).casefold()
    ][:3]
