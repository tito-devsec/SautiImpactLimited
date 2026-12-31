"""Bilingual reviewed age-filtered library; preserves the existing offline lesson API."""

import re
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import Response
from pydantic import AnyUrl, Field, field_validator

from ..common import DB, ID, OK, Input, audit, require, today
from ..db import execute, one, rows, settings
from ..retrieval import Article, retrieve
from .auth import Admin, Staff, User
from .lessons import encoder
from .school_access import AgeBand, EventUser, Portal, PortalPrincipal, require_focal

router = APIRouter(prefix="/api/v1", tags=["Age-filtered learning"])
Category = Literal["my_body", "say_no", "education", "inclusion", "safety", "menstrual"]


class AgeContentInput(Input):
    age_band: AgeBand
    category: Category
    title_en: str = Field(min_length=3, max_length=180)
    title_sw: str = Field(min_length=3, max_length=180)
    body_en: str = Field(min_length=5, max_length=4000)
    body_sw: str = Field(min_length=5, max_length=4000)
    source: str = Field(max_length=512)
    reference: str = Field(min_length=3, max_length=200)
    valid_until: date
    audio_en: UUID | None = None
    audio_sw: UUID | None = None
    sign_video: UUID | None = None

    @field_validator("source")
    @classmethod
    def source_url(cls, v):
        url = AnyUrl(v)
        if url.scheme != "https" or not url.host or url.username or url.password:
            raise ValueError("Public HTTPS source required")
        return v


class AgeContent(AgeContentInput, ID):
    approved: bool


FIELDS = """c.id,c.age_band,c.category,c.title_en,c.title_sw,c.body_en,c.body_sw,c.source,c.reference,c.valid_until,
CASE WHEN a.reviewer IS NOT NULL THEN c.audio_en ELSE NULL END audio_en,
CASE WHEN b.reviewer IS NOT NULL THEN c.audio_sw ELSE NULL END audio_sw,
CASE WHEN v.reviewer IS NOT NULL THEN c.sign_video ELSE NULL END sign_video,c.reviewer IS NOT NULL approved"""
FROM = """ FROM age_content c LEFT JOIN media_asset a ON a.id=c.audio_en LEFT JOIN media_asset b ON b.id=c.audio_sw LEFT JOIN media_asset v ON v.id=c.sign_video """


def check_media(s, body):
    for asset, fmt in [
        (body.audio_en, "audio"),
        (body.audio_sw, "audio"),
        (body.sign_video, "sign_tz"),
    ]:
        if asset:
            require(
                one(
                    s,
                    "SELECT 1 FROM media_asset WHERE id=:i AND format=:f AND reviewer IS NOT NULL",
                    i=asset,
                    f=fmt,
                ),
                422,
                "media_unavailable",
            )


@router.post("/admin/learning", status_code=201)
def create(s: DB, user: Admin, body: AgeContentInput) -> ID:
    require(
        body.valid_until >= today() and (body.age_band != "6-9" or body.category != "menstrual"),
        422,
        "invalid_content",
    )
    check_media(s, body)
    return ID(
        **one(
            s,
            """INSERT INTO age_content(age_band,category,title_en,title_sw,body_en,body_sw,source,reference,valid_until,audio_en,audio_sw,sign_video,author)
      VALUES(:age_band,:category,:title_en,:title_sw,:body_en,:body_sw,:source,:reference,:valid_until,:audio_en,:audio_sw,:sign_video,:u) RETURNING id""",
            u=user.id,
            **body.model_dump(),
        )
    )


@router.get("/admin/learning")
def all_content(s: DB, user: Admin) -> list[AgeContent]:
    return rows(s, "SELECT " + FIELDS + FROM + " ORDER BY c.valid_until DESC,c.id LIMIT 200")


@router.put("/admin/learning/{content_id}/approval")
def approve(s: DB, user: Admin, content_id: UUID, approved: bool) -> OK:
    if approved:
        c = one(s, "SELECT * FROM age_content WHERE id=:i", i=content_id)
        require(c, 404, "content_not_found")
        check_media(
            s, AgeContentInput(**{k: v for k, v in c.items() if k in AgeContentInput.model_fields})
        )
    require(
        execute(
            s,
            "UPDATE age_content SET reviewer=:r WHERE id=:i AND (NOT :a OR (author<>:u AND valid_until>=:d))",
            r=user.id if approved else None,
            i=content_id,
            a=approved,
            u=user.id,
            d=today(),
        ).rowcount,
        409,
        "content_review_unavailable",
    )
    audit(s, user.id, "age_content_approved" if approved else "age_content_withdrawn", content_id)
    return OK()


def list_content(s, band, category=None):
    return rows(
        s,
        "SELECT "
        + FIELDS
        + FROM
        + " WHERE c.age_band=:b AND c.reviewer IS NOT NULL AND c.valid_until>=:d AND (cast(:cat as text) IS NULL OR c.category=:cat) ORDER BY c.category,c.id LIMIT 100",
        b=band,
        d=today(),
        cat=category,
    )


@router.get("/learning")
def learner_content(s: DB, user: Portal, category: Category | None = None) -> list[AgeContent]:
    return list_content(s, user.age_band, category)


class AgeSearch(Input):
    query: str = Field(min_length=2, max_length=120)
    locale: Literal["en", "sw"] = "sw"


def search_library(s, band, body):
    cards = [r for r in list_content(s, band) if r["category"] != "menstrual"]
    if not cards:
        return []
    cfg = settings()
    if cfg.rights_model_path:
        articles = [
            Article(
                key=str(r["id"]),
                title=r["title_" + body.locale],
                summary=r["body_" + body.locale],
                jurisdiction="TZ",
                audience=band,
                section=r["reference"],
                source=r["source"],
                approved=True,
                valid_until=r["valid_until"],
            )
            for r in cards
        ]
        hits = retrieve(
            articles,
            body.query,
            encoder=encoder(cfg.rights_model_path, cfg.rights_model_sha256),
            jurisdiction="TZ",
            audience=band,
            as_of=today(),
            threshold=cfg.rights_similarity_threshold,
        )
        by_id = {str(r["id"]): r for r in cards}
        return [by_id[a.key] for a in hits]
    tokens = set(re.findall(r"\w{2,}", body.query.casefold()))

    def score(r):
        return len(
            tokens.intersection(
                re.findall(
                    r"\w{2,}",
                    (r["title_" + body.locale] + " " + r["body_" + body.locale]).casefold(),
                )
            )
        )

    return sorted((r for r in cards if score(r)), key=score, reverse=True)[:3]


@router.post("/learning/rights/search")
def learner_rights_search(s: DB, user: Portal, body: AgeSearch) -> list[AgeContent]:
    return search_library(s, user.age_band, body)


@router.post("/schools/{school_id}/learning/rights/search")
def teacher_rights_search(
    s: DB, user: User, school_id: UUID, age_band: AgeBand, body: AgeSearch
) -> list[AgeContent]:
    require_focal(s, school_id, user.id)
    return search_library(s, age_band, body)


@router.get("/schools/{school_id}/learning")
def teacher_content(
    s: DB, user: User, school_id: UUID, age_band: AgeBand, category: Category | None = None
) -> list[AgeContent]:
    require_focal(s, school_id, user.id)
    return list_content(s, age_band, category)


@router.get(
    "/learning/{content_id}/media/{asset_id}",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
def content_media(
    s: DB, user: EventUser, content_id: UUID, asset_id: UUID, school_id: UUID | None = Query(None)
):
    if isinstance(user, Staff):
        require(school_id is not None, 403, "school_required")
        require_focal(s, school_id, user.id)
    c = one(
        s,
        "SELECT age_band FROM age_content WHERE id=:i AND reviewer IS NOT NULL AND valid_until>=:d AND :a IN(audio_en,audio_sw,sign_video)",
        i=content_id,
        a=asset_id,
        d=today(),
    )
    require(c, 404, "content_not_found")
    if isinstance(user, PortalPrincipal):
        require(c["age_band"] == user.age_band, 404, "content_not_found")
    asset = one(
        s,
        "SELECT data,mime FROM media_asset WHERE id=:i AND reviewer IS NOT NULL AND format IN ('audio','sign_tz')",
        i=asset_id,
    )
    require(asset, 404, "asset_not_found")
    return Response(
        bytes(asset["data"]),
        media_type=asset["mime"],
        headers={"Content-Security-Policy": "default-src 'none'; sandbox"},
    )
