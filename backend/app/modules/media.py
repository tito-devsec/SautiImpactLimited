"""Immutable, dual-reviewed educational assets. No external URL fetching or arbitrary HTML."""

import hashlib
import re
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Header, Query
from fastapi.responses import Response
from pydantic import Field

from ..common import DB, ID, OK, Input, audit, require, today
from ..db import execute, one, rows
from .auth import Admin

router = APIRouter(tags=["Educational media"])
Format = Literal["audio", "sign_tz", "icon", "captions", "transcript"]
MAX_BYTES = 5_000_000
TYPES = {
    "audio/mpeg": ("audio", "mp3"),
    "audio/ogg": ("audio", "ogg"),
    "video/mp4": ("sign_tz", "mp4"),
    "video/webm": ("sign_tz", "webm"),
    "image/png": ("icon", "png"),
    "image/webp": ("icon", "webp"),
    "text/vtt": ("captions", "vtt"),
    "text/plain": ("transcript", "txt"),
}


class Asset(ID):
    path: str
    format: Format
    mime: str
    sha256: str
    size: int
    approved: bool
    source: str
    license: str


class Upload(Input):
    # Bounded base64 length; request middleware also caps the actual wire size.
    mime: Literal[
        "audio/mpeg",
        "audio/ogg",
        "video/mp4",
        "video/webm",
        "image/png",
        "image/webp",
        "text/vtt",
        "text/plain",
    ]
    source: str = Field(min_length=3, max_length=200)
    license: Literal["CC-BY-4.0", "CC0-1.0", "owned-with-permission"]
    payload: str = Field(min_length=4, max_length=6_666_668)
    no_child_identifiers: Literal[True]


class Approval(Input):
    approved: bool
    safeguarding_reviewed: bool = False
    rights_verified: bool = False
    format_verified: bool = False


def plausible(mime, data):
    if mime == "audio/mpeg":
        return data.startswith(b"ID3") or (
            len(data) > 2 and data[0] == 255 and data[1] & 224 == 224
        )
    if mime == "audio/ogg":
        return data.startswith(b"OggS")
    if mime == "video/mp4":
        return len(data) > 12 and data[4:8] == b"ftyp"
    if mime == "video/webm":
        return data.startswith(b"\x1a\x45\xdf\xa3")
    if mime == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if mime == "image/webp":
        return data.startswith(b"RIFF") and data[8:12] == b"WEBP"
    try:
        decoded = data.decode("utf-8")
        # Plain text only, no markup, script or binary controls.
        return (
            not any(ord(c) < 32 and c not in "\t\r\n" for c in decoded)
            and "<" not in decoded
            and (mime != "text/vtt" or decoded.startswith("WEBVTT"))
        )
    except UnicodeError:
        return False


FIELDS = "id,path,format,mime,sha256,size,reviewer IS NOT NULL approved,source,license"


@router.post("/api/v1/admin/media", status_code=201)
def upload(s: DB, staff: Admin, body: Upload) -> Asset:
    import base64

    try:
        data = base64.b64decode(body.payload, validate=True)
    except ValueError:
        require(False, 422, "invalid_media")
    require(0 < len(data) <= MAX_BYTES and plausible(body.mime, data), 422, "invalid_media")
    fmt, ext = TYPES[body.mime]
    identifier = uuid4()
    path = f"/media/{identifier}.{ext}"
    r = one(
        s,
        """INSERT INTO media_asset(id,path,format,mime,sha256,size,data,creator,source,license)
    VALUES(:i,:p,:f,:m,:h,:n,:d,:u,:source,:license) RETURNING """
        + FIELDS,
        i=identifier,
        p=path,
        f=fmt,
        m=body.mime,
        h=hashlib.sha256(data).hexdigest(),
        n=len(data),
        d=data,
        u=staff.id,
        source=body.source,
        license=body.license,
    )
    audit(s, staff.id, "media_uploaded", identifier)
    return Asset(**r)


@router.get("/api/v1/admin/media")
def assets(
    s: DB, staff: Admin, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[Asset]:
    return rows(
        s,
        "SELECT " + FIELDS + " FROM media_asset ORDER BY created DESC,id LIMIT :n OFFSET :o",
        n=limit,
        o=offset,
    )


@router.put("/api/v1/admin/media/{asset_id}")
def review(s: DB, staff: Admin, asset_id: str, body: Approval) -> OK:
    from uuid import UUID

    try:
        identifier = UUID(asset_id)
    except ValueError:
        require(False, 404, "asset_not_found")
    require(
        not body.approved
        or (body.safeguarding_reviewed and body.rights_verified and body.format_verified),
        422,
        "review_required",
    )
    r = execute(
        s,
        "UPDATE media_asset SET reviewer=:u WHERE id=:i AND (NOT :a OR creator<>:reviewer)",
        u=staff.id if body.approved else None,
        i=identifier,
        a=body.approved,
        reviewer=staff.id,
    )
    require(r.rowcount, 409, "review_unavailable")
    audit(s, staff.id, "media_published" if body.approved else "media_withdrawn", identifier)
    return OK()


def verify_references(s, media):
    for m in media:
        require(
            one(
                s,
                "SELECT 1 FROM media_asset WHERE path=:p AND format=:f AND sha256=:h AND size=:n AND reviewer IS NOT NULL",
                p=m.path,
                f=m.format,
                h=m.sha256,
                n=m.size,
            ),
            422,
            "media_unavailable",
        )


def strip_withdrawn(s, cards):
    # A revoked asset is no longer advertised even if an earlier lesson still refers to it.
    for c in cards:
        c = dict(c)
        c["media"] = [
            m
            for m in c["media"]
            if one(
                s,
                "SELECT 1 FROM media_asset WHERE path=:p AND reviewer IS NOT NULL AND sha256=:h AND size=:n AND format=:f",
                p=m["path"],
                h=m["sha256"],
                n=m["size"],
                f=m["format"],
            )
        ]
        yield c


class MediaResponse(Response):
    media_type = "application/octet-stream"


@router.get(
    "/media/{filename}",
    response_class=MediaResponse,
    responses={
        200: {
            "description": "Published educational media",
            "content": {
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}}
            },
        },
        206: {"description": "Partial media"},
        416: {"description": "Invalid range"},
    },
)
def serve(s: DB, filename: str, range_header: Annotated[str | None, Header(alias="Range")] = None):
    require(re.fullmatch(r"[a-f0-9-]{36}\.[a-z0-9]{2,4}", filename), 404, "asset_not_found")
    path = "/media/" + filename
    row = one(
        s,
        """SELECT m.data,m.mime,m.sha256,m.size FROM media_asset m
    WHERE m.path=:p AND m.reviewer IS NOT NULL AND EXISTS (
    SELECT 1 FROM lesson l, jsonb_array_elements(l.media) asset
    WHERE l.reviewer IS NOT NULL AND l.valid_until>=:d AND asset->>'path'=m.path AND asset->>'sha256'=m.sha256)""",
        p=path,
        d=today(),
    )
    require(row, 404, "asset_not_found")
    data = bytes(row["data"])
    n = row["size"]
    headers = {
        "Accept-Ranges": "bytes",
        "ETag": '"' + row["sha256"] + '"',
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "X-Content-Type-Options": "nosniff",
        "Content-Disposition": "inline; filename=" + filename,
    }
    if range_header:
        match = re.fullmatch(r"bytes=(\d{1,10})-(\d{0,10})", range_header)
        if not match or not 0 <= int(match[1]) < n or (match[2] and int(match[2]) < int(match[1])):
            return Response(status_code=416, headers={**headers, "Content-Range": f"bytes */{n}"})
        start, end = int(match[1]), min(n - 1, int(match[2])) if match[2] else n - 1
        return Response(
            data[start : end + 1],
            status_code=206,
            media_type=row["mime"],
            headers={**headers, "Content-Range": f"bytes {start}-{end}/{n}"},
        )
    return Response(data, media_type=row["mime"], headers=headers)


@router.get(
    "/api/v1/admin/media/{asset_id}/preview",
    response_class=MediaResponse,
    responses={
        200: {
            "description": "Restricted review copy",
            "content": {
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}}
            },
        }
    },
)
def preview(s: DB, staff: Admin, asset_id: str):
    from uuid import UUID

    try:
        identifier = UUID(asset_id)
    except ValueError:
        require(False, 404, "asset_not_found")
    row = one(s, "SELECT data FROM media_asset WHERE id=:i", i=identifier)
    require(row, 404, "asset_not_found")
    audit(s, staff.id, "media_previewed", identifier)
    return Response(
        bytes(row["data"]),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename={identifier}.review",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )
