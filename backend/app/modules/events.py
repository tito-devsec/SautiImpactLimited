"""Accessible school events. Learner data is never returned to organizers or admins."""

import csv
import io
import json
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import Response
from pydantic import Field, field_validator

from ..common import DB, ID, OK, Input, audit, require, today
from ..crypto import staff_cipher
from ..db import execute, one, rows
from .auth import User
from .school_access import EventUser, Portal, PortalPrincipal, focal, require_focal, verified_school

router = APIRouter(prefix="/api/v1/events", tags=["Accessible events"])
Category = Literal["visit", "training", "club", "sports", "health"]
Feature = Literal[
    "sign_language_interpreter",
    "wheelchair_accessible",
    "braille_materials",
    "audio_description",
    "accessible_toilet",
    "transport",
]
Support = Literal[
    "interpreter", "mobility_assistance", "menstrual_kit", "transport", "trusted_female_teacher"
]
Attendance = Literal["unmarked", "present", "absent"]
EventStatus = Literal["pending", "approved", "cancelled"]


class EventInput(Input):
    title_en: str = Field(min_length=2, max_length=120)
    title_sw: str = Field(min_length=2, max_length=120)
    description_en: str = Field(min_length=2, max_length=2000)
    description_sw: str = Field(min_length=2, max_length=2000)
    starts_at: datetime
    location: str = Field(min_length=2, max_length=200)
    category: Category
    features: list[Feature] = Field(default_factory=list, max_length=6)
    capacity: int = Field(strict=True, ge=1, le=2000)
    image_id: UUID | None = None

    @field_validator("starts_at")
    @classmethod
    def timestamp(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timezone offset required")
        return value

    @field_validator("features")
    @classmethod
    def unique_features(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("duplicate features")
        return value


class EventCreate(EventInput):
    school: UUID
    organizer: UUID | None = None


class AccessibleEvent(EventInput, ID):
    school: UUID
    school_name: str
    organizer: UUID | None
    organizer_name: str | None
    status: EventStatus
    revision: int
    can_edit: bool
    can_approve: bool
    can_roster: bool
    can_rsvp: bool


class SchoolChoice(ID):
    name: str
    organizer: UUID | None = None
    organizer_name: str | None = None
    can_approve: bool = False
    can_create: bool = False
    can_welfare: bool = False


class Context(Input):
    role: Literal["admin", "staff", "student", "guardian"]
    schools: list[SchoolChoice]


def can_organize(s, user, school, organizer):
    if user.admin:
        return organizer is None or bool(
            one(
                s, "SELECT 1 FROM organization WHERE id=:i AND kind='ngo' AND verified", i=organizer
            )
        )
    return bool(
        organizer
        and one(
            s,
            """SELECT 1 FROM school_event_partner p JOIN membership m ON m.org=p.ngo
        JOIN organization n ON n.id=p.ngo JOIN organization o ON o.id=p.school
        WHERE p.school=:o AND p.ngo=:n AND m.staff_id=:u AND m.role='coordinator' AND n.verified AND o.verified""",
            o=school,
            n=organizer,
            u=user.id,
        )
    )


@router.get("/context")
def context(s: DB, user: EventUser) -> Context:
    if isinstance(user, PortalPrincipal):
        return Context(role=user.role, schools=[])
    if user.admin:
        return Context(
            role="admin",
            schools=rows(
                s,
                "SELECT id,name,true can_create,false can_approve FROM organization WHERE kind='school' AND verified ORDER BY name LIMIT 500",
            ),
        )
    return Context(
        role="staff",
        schools=rows(
            s,
            """SELECT o.id,o.name,NULL::uuid organizer,NULL::text organizer_name,true can_approve,false can_create,false can_welfare
        FROM school_focal f JOIN organization o ON o.id=f.school JOIN membership m ON m.org=f.school AND m.staff_id=f.staff_id
        WHERE f.staff_id=:u AND o.verified AND m.role IN ('teacher','matron','safeguarding')
        UNION ALL SELECT o.id,o.name,n.id organizer,n.name organizer_name,false can_approve,true can_create,false can_welfare
        FROM school_event_partner p JOIN organization o ON o.id=p.school JOIN organization n ON n.id=p.ngo
        JOIN membership m ON m.org=p.ngo WHERE m.staff_id=:u AND m.role='coordinator' AND o.verified AND n.verified
        UNION ALL SELECT o.id,o.name,NULL::uuid organizer,NULL::text organizer_name,false can_approve,false can_create,true can_welfare FROM school_welfare w JOIN organization o ON o.id=w.school WHERE w.staff_id=:u AND o.verified
        ORDER BY name LIMIT 500""",
            u=user.id,
        ),
    )


FIELDS = """e.id,e.school,o.name school_name,e.organizer,n.name organizer_name,e.creator,e.title_en,e.title_sw,
e.description_en,e.description_sw,e.starts_at,e.location,e.category,e.features,e.capacity,
CASE WHEN a.reviewer IS NOT NULL THEN e.image_id ELSE NULL END image_id,e.status,e.revision"""
FROM = """ FROM accessible_event e JOIN organization o ON o.id=e.school
LEFT JOIN organization n ON n.id=e.organizer LEFT JOIN media_asset a ON a.id=e.image_id """
SCOPE = """o.verified AND (:admin OR EXISTS(SELECT 1 FROM school_focal f JOIN membership m ON m.org=f.school AND m.staff_id=f.staff_id
WHERE f.school=e.school AND f.staff_id=:u AND m.role IN ('teacher','matron','safeguarding'))
OR EXISTS(SELECT 1 FROM school_event_partner p JOIN membership m ON m.org=p.ngo WHERE p.school=e.school AND p.ngo=e.organizer
AND m.staff_id=:u AND m.role='coordinator' AND n.verified))"""


def decorate(s, user, r):
    fields = {k: v for k, v in r.items() if k in AccessibleEvent.model_fields}
    if isinstance(user, PortalPrincipal):
        return AccessibleEvent(
            **fields,
            can_edit=False,
            can_approve=False,
            can_roster=False,
            can_rsvp=user.role == "student"
            and r["status"] == "approved"
            and r["starts_at"] > datetime.now(UTC),
        )
    teacher = bool(not user.admin and focal(s, r["school"], user.id))
    return AccessibleEvent(
        **fields,
        can_edit=r["status"] != "cancelled"
        and r["starts_at"] > datetime.now(UTC)
        and can_organize(s, user, r["school"], r["organizer"]),
        can_approve=teacher
        and r["status"] == "pending"
        and r["creator"] != user.id
        and r["starts_at"] > datetime.now(UTC),
        can_roster=teacher,
        can_rsvp=False,
    )


def get_event(s, user, event_id):
    if isinstance(user, PortalPrincipal):
        require(user.role == "student", 403, "student_required")
        r = one(
            s,
            "SELECT "
            + FIELDS
            + FROM
            + """ WHERE e.id=:i AND e.school=:o AND o.verified
            AND (e.status='approved' OR (e.status='cancelled' AND EXISTS(SELECT 1 FROM event_rsvp r WHERE r.event_id=e.id AND r.learner_id=:l)))""",
            i=event_id,
            o=user.school,
            l=user.learner_id,
        )
    else:
        r = one(
            s,
            "SELECT " + FIELDS + FROM + " WHERE e.id=:i AND " + SCOPE,
            i=event_id,
            admin=user.admin,
            u=user.id,
        )
    require(r, 404, "event_not_found")
    return r


@router.get("")
def list_events(
    s: DB, user: EventUser, limit: int = Query(100, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[AccessibleEvent]:
    if isinstance(user, PortalPrincipal):
        require(user.role == "student", 403, "student_required")
        data = rows(
            s,
            "SELECT "
            + FIELDS
            + FROM
            + " WHERE o.verified AND e.school=:o AND e.status='approved' AND e.starts_at>=now() ORDER BY e.starts_at,e.id LIMIT :n OFFSET :p",
            o=user.school,
            n=limit,
            p=offset,
        )
    else:
        data = rows(
            s,
            "SELECT "
            + FIELDS
            + FROM
            + " WHERE "
            + SCOPE
            + " ORDER BY e.starts_at DESC,e.id LIMIT :n OFFSET :p",
            admin=user.admin,
            u=user.id,
            n=limit,
            p=offset,
        )
    return [decorate(s, user, r) for r in data]


def validate_event(s, body):
    require(body.starts_at > datetime.now(UTC), 422, "event_in_past")
    if body.image_id:
        require(
            one(
                s,
                "SELECT 1 FROM media_asset WHERE id=:i AND format='icon' AND reviewer IS NOT NULL",
                i=body.image_id,
            ),
            422,
            "image_not_approved",
        )


@router.post("", status_code=201)
def create(s: DB, user: User, body: EventCreate) -> ID:
    verified_school(s, body.school)
    require(can_organize(s, user, body.school, body.organizer), 403, "organizer_required")
    validate_event(s, body)
    r = one(
        s,
        """INSERT INTO accessible_event(school,organizer,creator,title_en,title_sw,description_en,description_sw,
      starts_at,location,category,features,capacity,image_id)
      VALUES(:school,:organizer,:u,:title_en,:title_sw,:description_en,:description_sw,:starts_at,:location,:category,:features,:capacity,:image_id) RETURNING id,school,creator,revision""",
        u=user.id,
        **body.model_dump(),
    )
    notify(s, r, "event_pending")
    audit(s, user.id, "event_created", r["id"])
    return ID(**r)


class MyRSVP(ID):
    event: AccessibleEvent
    status: Literal["going", "cancelled"]
    support: list[Support]
    attendance: Attendance


def supports(ciphertext):
    return json.loads(staff_cipher().decrypt(bytes(ciphertext)))


@router.get("/my")
def my_events(s: DB, user: Portal) -> list[MyRSVP]:
    require(user.role == "student", 403, "student_required")
    data = rows(
        s,
        "SELECT "
        + FIELDS
        + """,r.id rsvp_id,r.status rsvp_status,r.support_cipher,r.attendance"""
        + FROM
        + " JOIN event_rsvp r ON r.event_id=e.id WHERE r.learner_id=:l AND e.school=:o AND o.verified AND e.status IN ('approved','cancelled') ORDER BY e.starts_at DESC LIMIT 100",
        l=user.learner_id,
        o=user.school,
    )
    return [
        MyRSVP(
            id=r["rsvp_id"],
            event=decorate(s, user, r),
            status=r["rsvp_status"],
            support=supports(r["support_cipher"]),
            attendance=r["attendance"],
        )
        for r in data
    ]


@router.get("/images")
def images(s: DB, user: User) -> list[ID]:
    # Only authorized event organizers can browse reviewed image references.
    require(
        user.admin
        or one(
            s,
            """SELECT 1 FROM membership m JOIN organization o ON o.id=m.org JOIN school_event_partner p ON p.ngo=m.org
       WHERE m.staff_id=:u AND m.role='coordinator' AND o.verified LIMIT 1""",
            u=user.id,
        ),
        403,
        "organizer_required",
    )
    return rows(
        s,
        "SELECT id FROM media_asset WHERE format='icon' AND reviewer IS NOT NULL ORDER BY created DESC LIMIT 100",
    )


class EventNotice(ID):
    kind: Literal["event_pending", "event_approved", "event_updated", "event_cancelled"]
    title_en: str
    title_sw: str
    body_en: str
    body_sw: str
    created: datetime
    read_at: datetime | None
    delivery_channel: Literal["in_app"]


def notify(s, e, kind):
    # No learner identifiers, support requests, contact details, or location in external-ready text.
    templates = {
        "event_pending": (
            "Event awaiting approval",
            "Tukio linasubiri idhini",
            "Review the proposed school event in your dashboard.",
            "Kagua tukio lililopendekezwa kwenye mfumo.",
        ),
        "event_approved": (
            "New school event",
            "Tukio jipya shuleni",
            "Your school has approved an event. Ask your school for details.",
            "Shule imeidhinisha tukio. Uliza shuleni kwa maelezo.",
        ),
        "event_updated": (
            "School event updated",
            "Tukio la shule limebadilika",
            "An event has been updated. Ask your school for details.",
            "Tukio limebadilika. Uliza shuleni kwa maelezo.",
        ),
        "event_cancelled": (
            "School event cancelled",
            "Tukio la shule limefutwa",
            "An event has been cancelled. Ask your school for details.",
            "Tukio limefutwa. Uliza shuleni kwa maelezo.",
        ),
    }
    en, sw, ben, bsw = templates[kind]
    if kind != "event_pending":
        execute(
            s,
            """INSERT INTO portal_notice(account_id,kind,event_id,revision,title_en,title_sw,body_en,body_sw)
            SELECT a.id,:k,:i,:r,:en,:sw,:ben,:bsw FROM portal_account a JOIN learner_profile l ON l.id=a.learner_id
            WHERE l.school=:o AND l.active AND a.active AND l.consent_until>=:d AND ((a.role='guardian')=(l.age_band='6-9'))
            ON CONFLICT DO NOTHING""",
            k=kind,
            i=e["id"],
            r=e["revision"],
            en=en,
            sw=sw,
            ben=ben,
            bsw=bsw,
            o=e["school"],
            d=today(),
        )
    execute(
        s,
        """INSERT INTO portal_notice(staff_id,kind,event_id,revision,title_en,title_sw,body_en,body_sw)
    SELECT recipient.staff_id,:k,:i,:r,:en,:sw,:ben,:bsw FROM (
      SELECT f.staff_id FROM school_focal f JOIN membership m ON m.org=f.school AND m.staff_id=f.staff_id JOIN staff u ON u.id=f.staff_id
      WHERE f.school=:o AND m.role IN ('teacher','matron','safeguarding') AND u.active
      UNION SELECT :creator WHERE :k<>'event_pending'
    ) recipient ON CONFLICT DO NOTHING""",
        k=kind,
        i=e["id"],
        r=e["revision"],
        en=en,
        sw=sw,
        ben=ben,
        bsw=bsw,
        o=e["school"],
        creator=e["creator"],
    )


@router.get("/notifications")
def notices(s: DB, user: EventUser) -> list[EventNotice]:
    if isinstance(user, PortalPrincipal):
        return rows(
            s,
            "SELECT id,kind,title_en,title_sw,body_en,body_sw,created,read_at,delivery_channel FROM portal_notice WHERE account_id=:a ORDER BY created DESC LIMIT 100",
            a=user.id,
        )
    return rows(
        s,
        "SELECT p.id,p.kind,p.title_en,p.title_sw,p.body_en,p.body_sw,p.created,p.read_at,p.delivery_channel"
        + FROM
        + " JOIN portal_notice p ON p.event_id=e.id WHERE p.staff_id=:u AND "
        + SCOPE
        + " ORDER BY p.created DESC LIMIT 100",
        u=user.id,
        admin=user.admin,
    )


@router.put("/notifications/{notice_id}/read")
def mark_read(s: DB, user: EventUser, notice_id: UUID) -> OK:
    if isinstance(user, PortalPrincipal):
        result = execute(
            s,
            "UPDATE portal_notice SET read_at=coalesce(read_at,now()) WHERE id=:i AND account_id=:a",
            i=notice_id,
            a=user.id,
        )
    else:
        notice = one(
            s,
            "SELECT event_id FROM portal_notice WHERE id=:i AND staff_id=:u",
            i=notice_id,
            u=user.id,
        )
        require(notice, 404, "notification_not_found")
        get_event(s, user, notice["event_id"])
        result = execute(
            s,
            "UPDATE portal_notice SET read_at=coalesce(read_at,now()) WHERE id=:i AND staff_id=:u",
            i=notice_id,
            u=user.id,
        )
    require(result.rowcount, 404, "notification_not_found")
    return OK()


@router.get("/{event_id}")
def detail(s: DB, user: EventUser, event_id: UUID) -> AccessibleEvent:
    return decorate(s, user, get_event(s, user, event_id))


@router.get(
    "/{event_id}/image",
    response_class=Response,
    responses={200: {"content": {"image/png": {}, "image/webp": {}}}},
)
def image(s: DB, user: EventUser, event_id: UUID):
    e = get_event(s, user, event_id)
    asset = one(
        s,
        "SELECT data,mime FROM media_asset WHERE id=:i AND format='icon' AND reviewer IS NOT NULL",
        i=e["image_id"],
    )
    require(asset, 404, "image_unavailable")
    return Response(
        bytes(asset["data"]),
        media_type=asset["mime"],
        headers={"Content-Security-Policy": "default-src 'none'; sandbox"},
    )


def locked(s, event_id):
    r = one(s, "SELECT * FROM accessible_event WHERE id=:i FOR UPDATE", i=event_id)
    require(r, 404, "event_not_found")
    return r


def seats(s, event_id):
    return one(
        s, "SELECT count(*) n FROM event_rsvp WHERE event_id=:i AND status='going'", i=event_id
    )["n"]


@router.put("/{event_id}")
def update(s: DB, user: User, event_id: UUID, body: EventInput) -> OK:
    get_event(s, user, event_id)
    e = locked(s, event_id)
    require(can_organize(s, user, e["school"], e["organizer"]), 403, "organizer_required")
    require(e["status"] != "cancelled" and e["starts_at"] > datetime.now(UTC), 409, "event_closed")
    validate_event(s, body)
    require(body.capacity >= seats(s, event_id), 409, "capacity_below_rsvps")
    execute(
        s,
        """UPDATE accessible_event SET title_en=:title_en,title_sw=:title_sw,description_en=:description_en,
       description_sw=:description_sw,starts_at=:starts_at,location=:location,category=:category,features=:features,
       capacity=:capacity,image_id=:image_id,status='pending',reviewer=NULL,revision=revision+1 WHERE id=:i""",
        i=event_id,
        **body.model_dump(),
    )
    e = dict(e)
    e["revision"] += 1
    notify(s, e, "event_pending")
    audit(s, user.id, "event_updated_pending_review", event_id)
    return OK()


@router.post("/{event_id}/approve")
def approve(s: DB, user: User, event_id: UUID) -> OK:
    get_event(s, user, event_id)
    e = locked(s, event_id)
    require_focal(s, e["school"], user.id)
    require(
        e["creator"] != user.id and e["status"] == "pending" and e["starts_at"] > datetime.now(UTC),
        409,
        "approval_unavailable",
    )
    if e["organizer"]:
        require(
            one(
                s,
                """SELECT 1 FROM school_event_partner p JOIN organization n ON n.id=p.ngo WHERE p.school=:o AND p.ngo=:n AND n.verified""",
                o=e["school"],
                n=e["organizer"],
            ),
            409,
            "partner_not_authorized",
        )
    execute(
        s,
        "UPDATE accessible_event SET status='approved',reviewer=:u WHERE id=:i",
        u=user.id,
        i=event_id,
    )
    notify(s, e, "event_approved" if e["revision"] == 1 else "event_updated")
    audit(s, user.id, "event_approved", event_id)
    return OK()


@router.post("/{event_id}/cancel")
def cancel(s: DB, user: User, event_id: UUID) -> OK:
    get_event(s, user, event_id)
    e = locked(s, event_id)
    require(
        can_organize(s, user, e["school"], e["organizer"]) or focal(s, e["school"], user.id),
        403,
        "event_manager_required",
    )
    require(e["status"] != "cancelled" and e["starts_at"] > datetime.now(UTC), 409, "event_closed")
    execute(
        s,
        "UPDATE accessible_event SET status='cancelled',revision=revision+1 WHERE id=:i",
        i=event_id,
    )
    e = dict(e)
    e["revision"] += 1
    notify(s, e, "event_cancelled")
    execute(
        s,
        "UPDATE event_rsvp SET status='cancelled',updated_at=now(),support_cipher=:empty,support_erased=true WHERE event_id=:i",
        i=event_id,
        empty=staff_cipher().encrypt(b"[]"),
    )
    audit(s, user.id, "event_cancelled", event_id)
    return OK()


class RSVPInput(Input):
    status: Literal["going", "cancelled"] = "going"
    support: list[Support] = Field(default_factory=list, max_length=5)

    @field_validator("support")
    @classmethod
    def unique_support(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("duplicate support")
        return value


@router.put("/{event_id}/rsvp")
def rsvp(s: DB, user: Portal, event_id: UUID, body: RSVPInput) -> ID:
    require(user.role == "student", 403, "student_required")
    # Lock the consent record before the event; withdrawal cannot race a new RSVP.
    require(
        one(
            s,
            "SELECT 1 FROM learner_profile WHERE id=:i AND school=:o AND active AND consent_until>=:d FOR UPDATE",
            i=user.learner_id,
            o=user.school,
            d=today(),
        ),
        403,
        "consent_required",
    )
    require(
        one(
            s, "SELECT 1 FROM accessible_event WHERE id=:i AND school=:o", i=event_id, o=user.school
        ),
        404,
        "event_not_found",
    )
    e = locked(s, event_id)
    require(
        e["starts_at"] > datetime.now(UTC)
        and (
            e["status"] == "approved" or (e["status"] == "pending" and body.status == "cancelled")
        ),
        409,
        "event_unavailable",
    )
    past = one(
        s,
        "SELECT id,status FROM event_rsvp WHERE event_id=:i AND learner_id=:l",
        i=event_id,
        l=user.learner_id,
    )
    require(body.status == "going" or past, 404, "rsvp_not_found")
    if body.status == "going" and (not past or past["status"] != "going"):
        require(seats(s, event_id) < e["capacity"], 409, "event_full")
    encrypted = staff_cipher().encrypt(
        json.dumps(body.support if body.status == "going" else []).encode()
    )
    r = one(
        s,
        """INSERT INTO event_rsvp(event_id,learner_id,support_cipher,status,support_erased) VALUES(:i,:l,:p,:st,:erased)
        ON CONFLICT(event_id,learner_id) DO UPDATE SET status=excluded.status,support_cipher=excluded.support_cipher,support_erased=excluded.support_erased,updated_at=now()
        RETURNING id""",
        i=event_id,
        l=user.learner_id,
        p=encrypted,
        st=body.status,
        erased=body.status == "cancelled",
    )
    return ID(**r)


class RosterRow(ID):
    learner_code: str
    age_band: Literal["10-12", "13-19"]
    status: Literal["going", "cancelled"]
    support: list[Support]
    attendance: Attendance


def roster_data(s, user, event_id):
    e = get_event(s, user, event_id)
    require_focal(s, e["school"], user.id)
    audit(s, user.id, "event_roster_accessed", event_id)
    return rows(
        s,
        """SELECT r.id,l.code learner_code,l.age_band,r.status,r.support_cipher,r.attendance
       FROM event_rsvp r JOIN learner_profile l ON l.id=r.learner_id
       WHERE r.event_id=:i AND l.school=:o AND l.active AND l.consent_until>=:d ORDER BY l.code LIMIT 2000""",
        i=event_id,
        o=e["school"],
        d=today(),
    )


@router.get("/{event_id}/roster")
def roster(s: DB, user: User, event_id: UUID) -> list[RosterRow]:
    return [
        RosterRow(**r, support=supports(r["support_cipher"]))
        for r in roster_data(s, user, event_id)
    ]


@router.get(
    "/{event_id}/attendance.csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}}},
)
def attendance_csv(s: DB, user: User, event_id: UUID):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["learner_code", "age_band", "rsvp_status", "attendance"])
    for r in roster_data(s, user, event_id):
        writer.writerow([r["learner_code"], r["age_band"], r["status"], r["attendance"]])
    audit(s, user.id, "event_attendance_exported", event_id)
    return Response(
        buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=attendance-{event_id}.csv"},
    )


class AttendanceInput(Input):
    attendance: Attendance


@router.put("/{event_id}/roster/{rsvp_id}/attendance")
def attendance(s: DB, user: User, event_id: UUID, rsvp_id: UUID, body: AttendanceInput) -> OK:
    e = get_event(s, user, event_id)
    require_focal(s, e["school"], user.id)
    require(
        e["status"] == "approved" and e["starts_at"] <= datetime.now(UTC),
        409,
        "attendance_not_open",
    )
    require(
        execute(
            s,
            """UPDATE event_rsvp r SET attendance=:a FROM learner_profile l
        WHERE r.id=:i AND r.event_id=:e AND r.learner_id=l.id AND l.school=:o AND l.active AND l.consent_until>=:d AND r.status='going'""",
            a=body.attendance,
            i=rsvp_id,
            e=event_id,
            o=e["school"],
            d=today(),
        ).rowcount,
        404,
        "rsvp_not_found",
    )
    audit(s, user.id, "event_attendance_marked", rsvp_id)
    return OK()
