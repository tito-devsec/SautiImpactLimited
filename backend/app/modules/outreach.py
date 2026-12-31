"""Public intake and stakeholder services. No access to school records."""

import json
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import ConfigDict, Field, model_validator

from ..common import DB, ID, OK, Input, audit, require
from ..crypto import staff_cipher
from ..db import execute, one, rows
from .auth import Admin, User, throttle
from .events import Category, Feature
from .onboarding import Invitation, InviteInfo, invite

router = APIRouter(prefix="/api/v1", tags=["Public website and stakeholders"])
Name = Annotated[str, Field(min_length=2, max_length=120)]
Message = Annotated[str, Field(min_length=5, max_length=1600)]
Kind = Literal["ngo", "government", "donor", "school", "community"]
Interest = Literal[
    "funding", "kits", "interpreters", "visits", "technical", "education", "inclusion"
]
Action = Literal["join", "host", "support"]
Status = Literal["submitted", "in_review", "approved", "declined", "closed"]


class Clean(Input):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Adult(Clean):
    contact: Name
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str = Field(pattern=r"^\+?[0-9]{9,15}$")
    consent: Literal[True]


class Profile(Adult):
    organization: Name
    kind: Kind
    region: Name
    interest: Interest


class Contact(Adult):
    message: Message


class Application(Profile):
    message: Message


class VisitRequest(Application):
    action: Action
    visit: UUID | None = None


class PartnerRequest(Clean):
    message: Message
    action: Action | None = None
    visit: UUID | None = None

    @model_validator(mode="after")
    def valid(self):
        if self.visit and not self.action:
            raise ValueError("choose an action")
        return self


class SafeCopy(Clean):
    title_en: Name
    title_sw: Name
    description_en: Message
    description_sw: Message


class PublicVisit(SafeCopy):
    id: UUID
    starts_at: datetime
    features: list[Feature]
    category: Category


class PublishVisit(SafeCopy):
    revision: int = Field(ge=1)
    permission_and_privacy_checked: Literal[True]


VISITS = """SELECT p.id,p.summary,e.starts_at,e.features,e.category FROM visit_publication p
 JOIN accessible_event e ON e.id=p.event_id AND p.revision=e.revision
 JOIN organization o ON o.id=e.school AND o.verified
 WHERE e.status='approved' AND e.starts_at>now() AND p.summary IS NOT NULL
 AND (e.organizer IS NULL OR EXISTS (SELECT 1 FROM school_event_partner sp JOIN organization n ON n.id=sp.ngo
 WHERE sp.ngo=e.organizer AND sp.school=e.school AND n.verified))"""


def visit_row(row):
    return PublicVisit(**row["summary"], **{k: v for k, v in row.items() if k != "summary"})


@router.get("/public/events")
def visits(s: DB, offset: int = Query(0, ge=0)) -> list[PublicVisit]:
    return [
        visit_row(r)
        for r in rows(s, VISITS + " ORDER BY e.starts_at,p.id LIMIT 50 OFFSET :pos", pos=offset)
    ]


@router.get("/public/events/{visit_id}")
def visit(s: DB, visit_id: UUID) -> PublicVisit:
    r = one(s, VISITS + " AND p.id=:i", i=visit_id)
    require(r, 404, "visit_unavailable")
    return visit_row(r)


@router.put("/admin/public-events/{event_id}")
def publish_visit(s: DB, admin: Admin, event_id: UUID, body: PublishVisit) -> ID:
    event = one(
        s,
        "SELECT revision,creator,status,starts_at>now() upcoming FROM accessible_event WHERE id=:i FOR UPDATE",
        i=event_id,
    )
    require(
        event
        and event["revision"] == body.revision
        and event["status"] == "approved"
        and event["upcoming"],
        409,
        "visit_unavailable",
    )
    require(event["creator"] != admin.id, 403, "independent_review_required")
    r = one(
        s,
        """INSERT INTO visit_publication(event_id,revision,summary) VALUES(:i,:rev,CAST(:content AS jsonb))
        ON CONFLICT(event_id) DO UPDATE SET revision=excluded.revision,summary=excluded.summary RETURNING id""",
        i=event_id,
        rev=body.revision,
        content=body.model_dump_json(include=set(SafeCopy.model_fields)),
    )
    audit(s, admin.id, "visit_published", event_id)
    return ID(**r)


@router.delete("/admin/public-events/{event_id}")
def withdraw_visit(s: DB, admin: Admin, event_id: UUID) -> OK:
    require(
        execute(
            s, "UPDATE visit_publication SET revision=0 WHERE event_id=:i", i=event_id
        ).rowcount,
        404,
        "visit_unavailable",
    )
    audit(s, admin.id, "visit_withdrawn", event_id)
    return OK()


def seal(data):
    return staff_cipher().encrypt(json.dumps(data).encode())


def unseal(value):
    return json.loads(staff_cipher().decrypt(bytes(value)))


def submit(s, kind, body, partner=None):
    if partner is None:
        throttle("outreach:" + body.email.casefold())
    vid = getattr(body, "visit", None)
    if vid:
        visit(s, vid)
    if getattr(body, "action", None) in ("join", "support"):
        require(vid, 422, "visit_required")
    return ID(
        **one(
            s,
            """INSERT INTO public_request(kind,partner,visit,payload_cipher)
        VALUES(:kind,:partner,:vid,:data) RETURNING id""",
            kind=kind,
            partner=partner,
            vid=vid,
            data=seal(body.model_dump(mode="json")),
        )
    )


@router.post("/public/contact", status_code=201)
def contact(s: DB, body: Contact) -> ID:
    return submit(s, "contact", body)


@router.post("/public/pilot-applications", status_code=201)
def apply_school(s: DB, body: Application) -> ID:
    require(body.kind == "school", 422, "school_required")
    return submit(s, "pilot", body)


@router.post("/public/partnership-inquiries", status_code=201)
def inquire(s: DB, body: Application) -> ID:
    return submit(s, "inquiry", body)


@router.post("/public/partner-applications", status_code=201)
def apply(s: DB, body: Application) -> ID:
    return submit(s, "application", body)


@router.post("/public/event-requests", status_code=201)
def request_visit(s: DB, body: VisitRequest) -> ID:
    return submit(s, "event", body)


def current_partner(s: DB, user: User) -> UUID:
    r = one(s, "SELECT id FROM stakeholder WHERE account=:u AND active", u=user.id)
    require(r and not user.admin, 403, "partner_required")
    return r["id"]


Partner = Annotated[UUID, Depends(current_partner)]


@router.get("/partner/profile")
def profile(s: DB, partner: Partner) -> Profile:
    return Profile(
        **unseal(
            one(s, "SELECT profile_cipher FROM stakeholder WHERE id=:i", i=partner)[
                "profile_cipher"
            ]
        )
    )


@router.patch("/partner/profile")
def edit(s: DB, partner: Partner, body: Profile, user: User) -> Profile:
    old = profile(s, partner)
    require((old.kind, old.organization) == (body.kind, body.organization), 422, "identity_locked")
    execute(
        s,
        "UPDATE stakeholder SET profile_cipher=:v WHERE id=:i",
        v=seal(body.model_dump()),
        i=partner,
    )
    audit(s, user.id, "stakeholder_updated", partner)
    return body


class RequestSummary(ID):
    kind: str
    status: Status
    created: datetime
    updated: datetime
    visit: UUID | None


class RequestNotice(RequestSummary):
    read_at: datetime | None


@router.get("/partner/notifications")
def notices(s: DB, partner: Partner, offset: int = Query(0, ge=0)) -> list[RequestNotice]:
    return rows(
        s,
        """SELECT id,kind,status,created,updated,visit,
        CASE WHEN read_at>=updated THEN read_at END read_at FROM public_request
        WHERE partner=:p ORDER BY updated DESC,id LIMIT 50 OFFSET :off""",
        p=partner,
        off=offset,
    )


class Seen(Input):
    ids: list[UUID] = Field(min_length=1, max_length=50)
    through: datetime


@router.put("/partner/notifications/read")
def mark_seen(s: DB, partner: Partner, body: Seen) -> OK:
    require(body.through.tzinfo, 422, "invalid_input")
    execute(
        s,
        """UPDATE public_request SET read_at=now() WHERE partner=:p AND id=ANY(:ids)
        AND updated<=:at""",
        p=partner,
        ids=body.ids,
        at=body.through,
    )
    return OK()


@router.get("/partner/requests")
def requests(s: DB, partner: Partner, offset: int = Query(0, ge=0)) -> list[RequestSummary]:
    return rows(
        s,
        """SELECT id,kind,status,created,updated,visit FROM public_request
    WHERE partner=:p ORDER BY created DESC,id LIMIT 50 OFFSET :pos""",
        p=partner,
        pos=offset,
    )


@router.post("/partner/requests", status_code=201)
def partner_inquiry(s: DB, partner: Partner, body: PartnerRequest) -> ID:
    require(body.action is None, 422, "inquiry_required")
    return submit(s, "inquiry", body, partner)


@router.post("/partner/event-requests", status_code=201)
def partner_visit(s: DB, partner: Partner, body: PartnerRequest) -> ID:
    require(body.action, 422, "action_required")
    return submit(s, "event", body, partner)


class ReviewRequest(Input):
    status: Literal["in_review", "declined", "approved", "closed"]


class InboxItem(RequestSummary):
    payload: dict
    partner: UUID | None
    profile: Profile | None


@router.get("/admin/outreach")
def review_queue(s: DB, admin: Admin, offset: int = Query(0, ge=0)) -> list[InboxItem]:
    data = rows(
        s,
        """SELECT r.*,p.profile_cipher FROM public_request r LEFT JOIN stakeholder p ON p.id=r.partner
        ORDER BY r.created DESC,r.id LIMIT 50 OFFSET :pos""",
        pos=offset,
    )
    audit(s, admin.id, "outreach_inbox_viewed")
    return [
        InboxItem(
            **r,
            payload=unseal(r["payload_cipher"]),
            profile=unseal(r["profile_cipher"]) if r["profile_cipher"] else None,
        )
        for r in data
    ]


@router.put("/admin/outreach/{request_id}")
def decide(s: DB, admin: Admin, request_id: UUID, body: ReviewRequest) -> OK:
    change = execute(
        s,
        """UPDATE public_request SET status=:state,updated=now() WHERE id=:i
        AND status IN ('submitted','in_review') AND (kind<>'application' OR :state<>'approved')""",
        state=body.status,
        i=request_id,
    )
    require(change.rowcount, 409, "review_unavailable")
    audit(s, admin.id, "outreach_" + body.status, request_id)
    return OK()


class Verify(Invitation):
    verified_adult_and_organization: Literal[True]


@router.post("/admin/outreach/{request_id}/invite", status_code=201)
def approve(s: DB, admin: Admin, request_id: UUID, body: Verify) -> InviteInfo:
    r = one(
        s,
        """SELECT payload_cipher,partner FROM public_request WHERE id=:i AND kind='application'
        AND status IN ('submitted','in_review','approved') FOR UPDATE""",
        i=request_id,
    )
    require(r, 409, "review_unavailable")
    p = r["partner"]
    if p:
        require(
            one(
                s,
                "SELECT 1 FROM stakeholder WHERE id=:p AND account IS NULL AND active FOR UPDATE",
                p=p,
            ),
            409,
            "already_enrolled",
        )
        execute(
            s,
            "DELETE FROM staff_invite WHERE id IN (SELECT invite FROM stakeholder_invitation WHERE partner=:p) AND claimed IS NULL",
            p=p,
        )
    else:
        fields = unseal(r["payload_cipher"])
        p = one(
            s,
            "INSERT INTO stakeholder(profile_cipher) VALUES(:v) RETURNING id",
            v=seal({k: fields[k] for k in Profile.model_fields}),
        )["id"]
    ticket = invite(s, admin, Invitation(username=body.username))
    execute(s, "INSERT INTO stakeholder_invitation(invite,partner) VALUES(:i,:p)", i=ticket.id, p=p)
    execute(
        s,
        "UPDATE public_request SET partner=:p,status='approved',updated=now() WHERE id=:i",
        p=p,
        i=request_id,
    )
    audit(s, admin.id, "partner_verified", p)
    return ticket


class Article(SafeCopy):
    category: Literal["story", "update", "resource"]
    publication_consent_checked: Literal[True]


class Published(SafeCopy):
    id: UUID
    category: str
    published: datetime


@router.post("/admin/articles", status_code=201)
def draft_article(s: DB, admin: Admin, body: Article) -> ID:
    return ID(
        **one(
            s,
            "INSERT INTO public_article(category,content,author) VALUES(:cat,CAST(:content AS jsonb),:u) RETURNING id",
            cat=body.category,
            content=body.model_dump_json(include=set(SafeCopy.model_fields)),
            u=admin.id,
        )
    )


@router.put("/admin/articles/{article_id}")
def release(s: DB, admin: Admin, article_id: UUID, publish: bool) -> OK:
    require(
        execute(
            s,
            """UPDATE public_article SET reviewer=CASE WHEN :yes THEN CAST(:u AS uuid) ELSE NULL END,
        published=CASE WHEN :yes THEN now() ELSE NULL END WHERE id=:i AND (NOT :yes OR author<>:u)""",
            yes=publish,
            u=admin.id,
            i=article_id,
        ).rowcount,
        409,
        "independent_review_required",
    )
    audit(s, admin.id, "article_published" if publish else "article_removed", article_id)
    return OK()


def published(s, category):
    return [
        Published(id=r["id"], category=r["category"], published=r["published"], **r["content"])
        for r in rows(
            s,
            """SELECT id,category,content,published FROM public_article
        WHERE category=:cat AND reviewer IS NOT NULL ORDER BY published DESC,id LIMIT 100""",
            cat=category,
        )
    ]


@router.get("/public/stories")
def stories(s: DB) -> list[Published]:
    return published(s, "story")


@router.get("/public/updates")
def updates(s: DB) -> list[Published]:
    return published(s, "update")


@router.get("/public/resources")
def resources(s: DB) -> list[Published]:
    return published(s, "resource")


@router.get("/partner/resources")
def partner_resources(s: DB, partner: Partner) -> list[Published]:
    return resources(s)


@router.get("/admin/articles/{article_id}")
def article_preview(s: DB, admin: Admin, article_id: UUID) -> Article:
    r = one(s, "SELECT category,content FROM public_article WHERE id=:i", i=article_id)
    require(r, 404, "article_unavailable")
    return Article(**r["content"], category=r["category"], publication_consent_checked=True)


class SchoolInvitation(Invitation):
    school_id: UUID
    role: Literal["head", "teacher", "matron", "safeguarding"]
    verified_adult_and_school: Literal[True]


@router.post("/admin/outreach/{request_id}/school-invite", status_code=201)
def school_invite(s: DB, admin: Admin, request_id: UUID, body: SchoolInvitation) -> InviteInfo:
    """Bind an adult's pilot application to a school and an independently checked role."""
    row = one(
        s,
        """SELECT id FROM public_request WHERE id=:i AND kind='pilot' AND partner IS NULL
        AND status IN ('submitted','in_review','approved') FOR UPDATE""",
        i=request_id,
    )
    require(row, 409, "review_unavailable")
    require(
        one(
            s,
            "SELECT id FROM organization WHERE id=:i AND verified AND kind='school' FOR SHARE",
            i=body.school_id,
        ),
        404,
        "school_not_found",
    )
    previous = one(
        s,
        """SELECT i.id, i.claimed FROM staff_invite i JOIN school_invitation a
        ON a.invite=i.id WHERE a.application=:i FOR UPDATE OF i""",
        i=request_id,
    )
    if previous:
        require(not previous["claimed"], 409, "already_enrolled")
        execute(s, "DELETE FROM staff_invite WHERE id=:i", i=previous["id"])
    ticket = invite(s, admin, Invitation(username=body.username))
    execute(
        s,
        """INSERT INTO school_invitation(invite,application,school,role)
        VALUES(:i,:r,:o,:role)""",
        i=ticket.id,
        r=request_id,
        o=body.school_id,
        role=body.role,
    )
    execute(
        s, "UPDATE public_request SET status='approved',updated=now() WHERE id=:i", i=request_id
    )
    audit(s, admin.id, "school_staff_invited_" + body.role, ticket.id)
    return ticket
