import base64
import hashlib
import json
import re
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import UUID

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import APIRouter
from pydantic import AnyUrl, Field, field_validator

from ..common import DB, ID, OK, Input, audit, require, today
from ..db import execute, one, rows, settings
from ..retrieval import Article, local_encoder, retrieve
from .auth import Admin
from .media import strip_withdrawn, verify_references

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
    verify_references(s, body.media)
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
    if approved:
        from ..db import one

        current = one(s, "SELECT media FROM lesson WHERE id=:i", i=lesson_id)
        require(current, 404, "lesson_not_found")
        verify_references(s, [Media(**m) for m in current["media"]])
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
    return list(
        strip_withdrawn(
            s,
            rows(
                s,
                "SELECT "
                + FIELDS
                + """ FROM lesson WHERE reviewer IS NOT NULL AND valid_until>=:d
    AND locale=:l AND audience=:a AND (cast(:t as text) IS NULL OR topic=:t) ORDER BY id""",
                l=locale,
                a=audience,
                t=topic,
                d=today(),
            ),
        )
    )


@router.post("/rights/search")
def search(s: DB, body: Search) -> list[Card]:
    """Return at most three current, reviewed cards for the selected audience."""
    q = body.query.strip().casefold()
    require(len(q) >= 2, 422, "short_query")
    cards = pack(body.locale, body.audience, s, "rights")
    cfg = settings()
    if cfg.rights_model_path:
        require(len(cards) <= 1000, 503, "rights_index_unavailable")
        articles = [
            Article(
                key=str(x["id"]),
                title=x["title"],
                summary=x["body"],
                jurisdiction="TZ",
                audience=x["audience"],
                section=x["section"] or "",
                source=x["source"],
                approved=True,
                valid_until=x["valid_until"],
            )
            for x in cards
        ]
        hits = retrieve(
            articles,
            q,
            encoder=encoder(cfg.rights_model_path, cfg.rights_model_sha256),
            jurisdiction="TZ",
            audience=body.audience,
            as_of=today(),
            threshold=cfg.rights_similarity_threshold,
        )
        by_id = {str(x["id"]): x for x in cards}
        return [by_id[x.key] for x in hits]
    tokens = set(re.findall(r"\w{3,}", q))

    def score(x):
        text = (x["title"] + " " + x["body"]).casefold()
        return (2 if q in text else 0) + len(tokens.intersection(re.findall(r"\w+", text)))

    return sorted((x for x in cards if score(x) > 0), key=score, reverse=True)[:3]


@lru_cache(maxsize=1)
def encoder(path, digest):
    return local_encoder(Path(path), digest)


class Manifest(Input):
    locale: Language
    audience: Audience
    expires: date
    key_id: str
    sha256: str
    payload: str
    signature: str


@router.get("/packs/{locale}/manifest")
def manifest(locale: Language, audience: Audience, s: DB, topic: Topic | None = None) -> Manifest:
    """Sign exact canonical bytes. Clients must pin the public key independently."""
    secret = settings().signing_key
    require(secret and secret.get_secret_value(), 503, "signing_unavailable")
    try:
        key = Ed25519PrivateKey.from_private_bytes(
            base64.b64decode(secret.get_secret_value(), validate=True)
        )
    except ValueError:
        require(False, 503, "signing_unavailable")
    cards = [Card(**row).model_dump(mode="json") for row in pack(locale, audience, s, topic)]
    expires = min(
        [today() + timedelta(days=7)]
        + [date.fromisoformat(card["valid_until"]) + timedelta(days=1) for card in cards]
    )
    raw = json.dumps(
        dict(
            locale=locale, audience=audience, topic=topic, expires=expires.isoformat(), cards=cards
        ),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    require(len(raw) <= 2_000_000, 503, "pack_too_large")
    return Manifest(
        locale=locale,
        audience=audience,
        expires=expires,
        key_id=hashlib.sha256(key.public_key().public_bytes_raw()).hexdigest(),
        sha256=hashlib.sha256(raw).hexdigest(),
        payload=base64.b64encode(raw).decode(),
        signature=base64.b64encode(key.sign(raw)).decode(),
    )
