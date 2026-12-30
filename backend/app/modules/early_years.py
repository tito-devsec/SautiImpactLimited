"""Teacher-led early years support. Assessment describes support needs, never diagnoses."""

import base64
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import Field

from ..common import DB, ID, OK, Input, audit, require, today
from ..crypto import staff_cipher
from ..db import execute, one, rows
from .auth import User
from .media import plausible
from .school_access import Portal, require_focal

router = APIRouter(prefix="/api/v1", tags=["Early years"])
Need = Literal["unknown", "support_needed", "no_current_need"]


def young(s, school, learner):
    require(
        one(
            s,
            "SELECT 1 FROM learner_profile WHERE id=:l AND school=:o AND age_band='6-9' AND active AND consent_until>=:d",
            l=learner,
            o=school,
            d=today(),
        ),
        404,
        "learner_not_found",
    )


class EarlyNeeds(Input):
    hearing: Need = "unknown"
    vision: Need = "unknown"
    mobility: Need = "unknown"
    learning: Need = "unknown"


@router.get("/schools/{school_id}/early-years/{learner_id}/needs")
def needs(s: DB, user: User, school_id: UUID, learner_id: UUID) -> EarlyNeeds:
    require_focal(s, school_id, user.id)
    young(s, school_id, learner_id)
    r = one(
        s,
        "SELECT hearing,vision,mobility,learning FROM early_needs WHERE learner_id=:l AND school=:o",
        l=learner_id,
        o=school_id,
    )
    return EarlyNeeds(**r) if r else EarlyNeeds()


@router.put("/schools/{school_id}/early-years/{learner_id}/needs")
def record_needs(s: DB, user: User, school_id: UUID, learner_id: UUID, body: EarlyNeeds) -> OK:
    require_focal(s, school_id, user.id)
    young(s, school_id, learner_id)
    execute(
        s,
        """INSERT INTO early_needs(learner_id,school,hearing,vision,mobility,learning,recorded_by)
      VALUES(:l,:o,:hearing,:vision,:mobility,:learning,:u) ON CONFLICT(learner_id) DO UPDATE SET
      hearing=excluded.hearing,vision=excluded.vision,mobility=excluded.mobility,learning=excluded.learning,recorded_by=excluded.recorded_by,updated=now()""",
        l=learner_id,
        o=school_id,
        u=user.id,
        **body.model_dump(),
    )
    audit(s, user.id, "early_needs_recorded", learner_id)
    return OK()


class EarlyAttendance(Input):
    day: date
    status: Literal["present", "absent"]


@router.put("/schools/{school_id}/early-years/{learner_id}/attendance")
def record_attendance(
    s: DB, user: User, school_id: UUID, learner_id: UUID, body: EarlyAttendance
) -> OK:
    require_focal(s, school_id, user.id)
    young(s, school_id, learner_id)
    require(body.day <= today(), 422, "future_day")
    execute(
        s,
        """INSERT INTO early_attendance(learner_id,school,day,status,recorded_by) VALUES(:l,:o,:day,:status,:u)
      ON CONFLICT(learner_id,day) DO UPDATE SET status=excluded.status,recorded_by=excluded.recorded_by,updated=now()""",
        l=learner_id,
        o=school_id,
        u=user.id,
        **body.model_dump(),
    )
    audit(s, user.id, "early_attendance_recorded", learner_id)
    return OK()


@router.get("/schools/{school_id}/early-years/{learner_id}/attendance")
def attendance_history(
    s: DB, user: User, school_id: UUID, learner_id: UUID
) -> list[EarlyAttendance]:
    require_focal(s, school_id, user.id)
    young(s, school_id, learner_id)
    return rows(
        s,
        "SELECT day,status FROM early_attendance WHERE learner_id=:l AND school=:o ORDER BY day DESC LIMIT 100",
        l=learner_id,
        o=school_id,
    )


class GuardianAlert(Input):
    day: date
    title_en: str
    title_sw: str
    body_en: str
    body_sw: str
    channel: Literal["in_app"] = "in_app"


@router.get("/early-years/guardian/alerts")
def guardian_alerts(s: DB, user: Portal) -> list[GuardianAlert]:
    require(user.role == "guardian", 403, "guardian_required")
    return [
        GuardianAlert(
            day=r["day"],
            title_en="School attendance alert",
            title_sw="Taarifa ya mahudhurio",
            body_en="Your school recorded an absence. Please contact the trusted school teacher.",
            body_sw="Shule imerekodi kutohudhuria. Tafadhali wasiliana na mwalimu mlezi.",
        )
        for r in rows(
            s,
            "SELECT day FROM early_attendance WHERE school=:o AND learner_id=:l AND status='absent' ORDER BY day DESC LIMIT 100",
            o=user.school,
            l=user.learner_id,
        )
    ]


class DeviceIssueInput(Input):
    device: Literal["hearing", "vision", "mobility", "communication", "other"]
    problem: Literal["broken", "missing"]


class DeviceIssue(DeviceIssueInput, ID):
    resolved: bool
    created: datetime


@router.post("/schools/{school_id}/early-years/{learner_id}/devices", status_code=201)
def device_report(
    s: DB, user: User, school_id: UUID, learner_id: UUID, body: DeviceIssueInput
) -> ID:
    require_focal(s, school_id, user.id)
    young(s, school_id, learner_id)
    result = one(
        s,
        "INSERT INTO early_device_issue(school,learner_id,device,problem,recorded_by) VALUES(:o,:l,:device,:problem,:u) RETURNING id",
        o=school_id,
        l=learner_id,
        u=user.id,
        **body.model_dump(),
    )
    audit(s, user.id, "early_device_reported", result["id"])
    return ID(**result)


@router.get("/schools/{school_id}/early-years/{learner_id}/devices")
def devices(s: DB, user: User, school_id: UUID, learner_id: UUID) -> list[DeviceIssue]:
    require_focal(s, school_id, user.id)
    young(s, school_id, learner_id)
    return rows(
        s,
        "SELECT id,device,problem,resolved,created FROM early_device_issue WHERE school=:o AND learner_id=:l ORDER BY created DESC LIMIT 100",
        o=school_id,
        l=learner_id,
    )


@router.put("/schools/{school_id}/early-years/{learner_id}/devices/{issue_id}/resolve")
def resolve_device(s: DB, user: User, school_id: UUID, learner_id: UUID, issue_id: UUID) -> OK:
    require_focal(s, school_id, user.id)
    young(s, school_id, learner_id)
    require(
        execute(
            s,
            "UPDATE early_device_issue SET resolved=true WHERE id=:i AND school=:o AND learner_id=:l",
            i=issue_id,
            o=school_id,
            l=learner_id,
        ).rowcount,
        404,
        "issue_not_found",
    )
    audit(s, user.id, "early_device_resolved", issue_id)
    return OK()


class GuardianAudio(Input):
    mime: Literal["audio/mpeg", "audio/ogg", "audio/webm", "audio/wav", "audio/mp4"]
    payload: str = Field(min_length=4, max_length=666668)
    guardian_voice_only: Literal[True]


class VoiceMessage(ID):
    learner_code: str | None = None
    mime: str
    size: int
    created: datetime
    read_at: datetime | None


def valid_audio(mime, data):
    if mime == "audio/webm":
        return plausible("video/webm", data)
    if mime == "audio/mp4":
        return plausible("video/mp4", data)
    if mime == "audio/wav":
        return len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WAVE"
    return plausible(mime, data)


@router.post("/early-years/guardian/voice", status_code=201)
def voice_upload(s: DB, user: Portal, body: GuardianAudio) -> ID:
    require(user.role == "guardian", 403, "guardian_required")
    require(
        one(
            s,
            "SELECT 1 FROM learner_profile WHERE id=:l AND school=:o AND age_band='6-9' AND active AND consent_until>=:d FOR UPDATE",
            l=user.learner_id,
            o=user.school,
            d=today(),
        ),
        403,
        "consent_required",
    )
    try:
        data = base64.b64decode(body.payload, validate=True)
    except ValueError:
        require(False, 422, "invalid_audio")
    require(0 < len(data) <= 500000 and valid_audio(body.mime, data), 422, "invalid_audio")
    # A guardian can queue at most ten messages per day; no child voice or identifiers.
    require(
        one(
            s,
            "SELECT count(*) n FROM guardian_voice WHERE learner_id=:l AND created>=now()-interval '1 day'",
            l=user.learner_id,
        )["n"]
        < 10,
        429,
        "voice_limit",
    )
    return ID(
        **one(
            s,
            "INSERT INTO guardian_voice(learner_id,school,mime,audio_cipher,size) VALUES(:l,:o,:m,:d,:n) RETURNING id",
            l=user.learner_id,
            o=user.school,
            m=body.mime,
            d=staff_cipher().encrypt(data),
            n=len(data),
        )
    )


@router.get("/early-years/guardian/voice")
def own_voice(s: DB, user: Portal) -> list[VoiceMessage]:
    require(user.role == "guardian", 403, "guardian_required")
    return rows(
        s,
        "SELECT id,mime,size,created,read_at FROM guardian_voice WHERE learner_id=:l AND school=:o ORDER BY created DESC LIMIT 50",
        l=user.learner_id,
        o=user.school,
    )


@router.get("/schools/{school_id}/early-years/voice")
def voice_inbox(s: DB, user: User, school_id: UUID) -> list[VoiceMessage]:
    require_focal(s, school_id, user.id)
    audit(s, user.id, "guardian_voice_inbox_accessed", school_id)
    return rows(
        s,
        """SELECT v.id,l.code learner_code,v.mime,v.size,v.created,v.read_at FROM guardian_voice v
      JOIN learner_profile l ON l.id=v.learner_id WHERE v.school=:o AND l.school=:o AND l.active AND l.consent_until>=:d ORDER BY v.created DESC LIMIT 100""",
        o=school_id,
        d=today(),
    )


@router.get(
    "/schools/{school_id}/early-years/voice/{message_id}/audio",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
def voice_play(s: DB, user: User, school_id: UUID, message_id: UUID):
    require_focal(s, school_id, user.id)
    r = one(
        s,
        """SELECT v.mime,v.audio_cipher FROM guardian_voice v JOIN learner_profile l ON l.id=v.learner_id
      WHERE v.id=:i AND v.school=:o AND l.school=:o AND l.active AND l.consent_until>=:d""",
        i=message_id,
        o=school_id,
        d=today(),
    )
    require(r, 404, "message_not_found")
    execute(
        s, "UPDATE guardian_voice SET read_at=coalesce(read_at,now()) WHERE id=:i", i=message_id
    )
    audit(s, user.id, "guardian_voice_accessed", message_id)
    return Response(
        staff_cipher().decrypt(bytes(r["audio_cipher"])),
        media_type=r["mime"],
        headers={"Content-Security-Policy": "default-src 'none'; sandbox"},
    )
