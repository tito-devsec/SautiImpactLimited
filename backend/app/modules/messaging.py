"""Assisted enrollment, independently reviewed templates and provider callbacks."""

import hashlib
import hmac
import re
import secrets
from datetime import date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query
from pydantic import BaseModel, Field, SecretStr, field_validator, model_validator

from ..common import DB, ID, OK, Input, audit, require, today
from ..crypto import sms_cipher
from ..db import execute, one, rows, settings
from ..integrations.nextsms import delivery_state
from .auth import Admin, digest, throttle
from .lessons import Audience, Language, Topic

router = APIRouter(prefix="/api/v1/messaging", tags=["NEXT-SMS"])
Phone = Annotated[str, Field(pattern=r"^(?:\+?255|0)[67][0-9]{8}$")]
State = Literal["pending", "active", "paused", "revoked"]
# Conservative subset of the single-part GSM alphabet. No automatic Unicode expansion.
PLAIN = re.compile(r"[A-Za-z0-9 .,?!:;()'\-+/=]+")


def normalized(phone):
    return "255" + phone.lstrip("+")[-9:]


def contact_cipher():
    return sms_cipher()


def phone_key(phone):
    secret = settings().sms_phone_key
    require(secret and len(secret.get_secret_value()) >= 32, 503, "phone_key_unavailable")
    return hmac.new(
        secret.get_secret_value().encode(),
        ("sms-contact:" + normalized(phone)).encode(),
        hashlib.sha256,
    ).hexdigest()


def authenticated(secret, actual):
    return bool(secret and actual and hmac.compare_digest(secret.get_secret_value(), actual))


class Consent(Input):
    phone: Phone
    recipient: Literal["guardian_managed", "child_managed", "adult_self"]
    audience: Audience
    locale: Language = "sw"
    topics: list[Topic] = Field(min_length=1, max_length=2)
    proof: UUID
    consent_version: Literal["v1"]
    expiry: date
    recipient_confirmed: Literal[True]
    safe_phone: Literal[True]
    guardian_verified: bool = False
    learner_assented: bool = False

    @model_validator(mode="after")
    def age(self):
        if self.audience == "18-24":
            if self.recipient != "adult_self":
                raise ValueError("Adult must consent directly")
        elif self.recipient == "adult_self" or not (
            self.guardian_verified and self.learner_assented
        ):
            raise ValueError("Guardian verification and assent required")
        if len(set(self.topics)) != len(self.topics):
            raise ValueError("Duplicate topics")
        return self


class Contact(ID):
    state: State
    audience: Audience
    recipient: Literal["guardian_managed", "child_managed", "adult_self"]
    topics: list[Topic]
    locale: Language
    expiry: date


class Enrolled(Contact):
    withdrawal_code: str


class Decision(Input):
    approved: bool
    evidence_verified: bool


class Stop(Input):
    phone: Phone
    keyword: Literal["ACHA", "STOP"]


class Withdraw(Input):
    code: str = Field(min_length=43, max_length=43)


class Template(Input):
    lesson: UUID
    body: str = Field(min_length=5, max_length=120)

    @field_validator("body")
    @classmethod
    def plain(cls, body):
        if not PLAIN.fullmatch(body):
            raise ValueError("Use short plain SMS characters")
        return body


class TemplateInfo(Template, ID):
    active: bool


class Delivery(ID):
    day: date
    mode: Literal["test", "live"]
    state: str
    provider_status: str | None
    template: UUID


class Callback(BaseModel):
    # Provider may add more fields. Process only the documented delivery fields.
    token: SecretStr
    messageId: str | int | None = None
    status: str | None = Field(default=None, max_length=80)
    id: str | int | None = None


FIELDS = "id,state,audience,recipient,topics,locale,expiry"


def stop(s, key):
    execute(s, "SELECT pg_advisory_xact_lock(hashtextextended(:key,0))", key=key)
    execute(
        s,
        "UPDATE sms_contact SET state='revoked',phone_cipher=NULL,changed=now() WHERE phone_key=:k",
        k=key,
    )
    execute(s, "INSERT INTO sms_optout(phone_key) VALUES(:k) ON CONFLICT DO NOTHING", k=key)


@router.post("/contacts", status_code=201)
def enroll(body: Consent, admin: Admin, s: DB) -> Enrolled:
    """Adult-assisted enrollment. Review signed/recorded consent outside the system."""
    return register_contact(s, body, admin.id)


def register_contact(s, body, actor):
    require(today() < body.expiry <= today() + timedelta(days=365), 422, "invalid_expiry")
    key = phone_key(body.phone)
    execute(s, "SELECT pg_advisory_xact_lock(hashtextextended(:key,0))", key=key)
    require(
        not one(s, "SELECT 1 FROM sms_optout WHERE phone_key=:k", k=key), 409, "suppressed_contact"
    )
    code = secrets.token_urlsafe(32)
    r = one(
        s,
        """INSERT INTO sms_contact(phone_key,phone_cipher,audience,recipient,locale,topics,proof,consent_version,expiry,creator,withdrawal_key)
     VALUES(:k,:phone,:audience,:recipient,:locale,:topics,:proof,:consent_version,:expiry,:u,:w) RETURNING """
        + FIELDS,
        k=key,
        phone=contact_cipher().encrypt(normalized(body.phone).encode()),
        u=actor,
        w=digest(code),
        **body.model_dump(
            exclude={
                "phone",
                "recipient_confirmed",
                "guardian_verified",
                "learner_assented",
                "safe_phone",
            }
        ),
    )
    audit(s, actor, "contact_pending", r["id"])
    return Enrolled(**r, withdrawal_code=code)


class JoinInvitation(ID):
    token: str
    expiry: datetime


class GuardianJoin(Input):
    token: str = Field(min_length=43, max_length=43)
    phone: Phone
    recipient: Literal["guardian_managed", "child_managed", "adult_self"]
    audience: Audience
    locale: Language = "sw"
    topics: list[Topic] = Field(min_length=1, max_length=2)
    consent_version: Literal["v1"]
    safe_phone: Literal[True]
    recipient_confirmed: Literal[True]
    guardian_declared: bool = False
    learner_assented: bool = False


@router.post("/join-invitations", status_code=201)
def create_join_invitation(s: DB, admin: Admin) -> JoinInvitation:
    """Give only to a verified adult through the approved partner workflow."""
    token = secrets.token_urlsafe(32)
    row = one(
        s,
        "INSERT INTO sms_join_invite(secret,creator,expiry) VALUES(:k,:u,now()+interval '48 hours') RETURNING id,expiry",
        k=digest(token),
        u=admin.id,
    )
    audit(s, admin.id, "sms_join_invited", row["id"])
    return JoinInvitation(**row, token=token)


@router.post("/join", status_code=201)
def guardian_join(s: DB, body: GuardianJoin) -> Enrolled:
    """Adult/guardian opt-in from home. No automatic activation or messages."""
    key = digest(body.token)
    throttle("sms-join:" + key)
    invitation = one(
        s,
        "SELECT i.* FROM sms_join_invite i JOIN staff u ON u.id=i.creator WHERE i.secret=:k AND NOT i.used AND i.expiry>now() AND u.active AND u.admin FOR UPDATE OF i",
        k=key,
    )
    require(invitation, 404, "invitation_unavailable")
    require(
        body.audience == "18-24" or (body.guardian_declared and body.learner_assented),
        422,
        "guardian_assent_required",
    )
    try:
        consent = Consent(
            **body.model_dump(exclude={"token", "guardian_declared"}),
            proof=invitation["id"],
            expiry=today() + timedelta(days=180),
            guardian_verified=body.guardian_declared,
        )
    except ValueError:
        require(False, 422, "invalid_consent")
    result = register_contact(s, consent, invitation["creator"])
    execute(s, "UPDATE sms_join_invite SET used=true WHERE id=:i", i=invitation["id"])
    return result


@router.delete("/join-invitations/{invite_id}")
def cancel_join(s: DB, admin: Admin, invite_id: UUID) -> OK:
    execute(s, "UPDATE sms_join_invite SET used=true WHERE id=:i", i=invite_id)
    audit(s, admin.id, "sms_join_revoked", invite_id)
    return OK()


@router.put("/contacts/{contact_id}/renew")
def renew(contact_id: UUID, body: Consent, s: DB, admin: Admin) -> Enrolled:
    """Renew positive consent before/after expiry; permanent opt-outs stay suppressed."""
    require(today() < body.expiry <= today() + timedelta(days=365), 422, "invalid_expiry")
    key = phone_key(body.phone)
    execute(s, "SELECT pg_advisory_xact_lock(hashtextextended(:key,0))", key=key)
    previous = one(
        s, "SELECT * FROM sms_contact WHERE id=:i AND phone_key=:k FOR UPDATE", i=contact_id, k=key
    )
    require(previous and previous["state"] != "revoked", 409, "contact_unavailable")
    require(
        previous["proof"] != body.proof
        and not one(s, "SELECT 1 FROM sms_optout WHERE phone_key=:k", k=key),
        409,
        "new_consent_required",
    )
    code = secrets.token_urlsafe(32)
    r = one(
        s,
        """UPDATE sms_contact SET
        audience=:audience,recipient=:recipient,locale=:locale,topics=:topics,proof=:proof,
        consent_version=:consent_version,expiry=:expiry,creator=:u,reviewer=NULL,state='pending',
        withdrawal_key=:w,changed=now() WHERE id=:i RETURNING """
        + FIELDS,
        i=contact_id,
        u=admin.id,
        w=digest(code),
        **body.model_dump(
            exclude={
                "phone",
                "recipient_confirmed",
                "guardian_verified",
                "learner_assented",
                "safe_phone",
            }
        ),
    )
    audit(s, admin.id, "contact_renewed", contact_id)
    return Enrolled(**r, withdrawal_code=code)


@router.get("/contacts")
def contacts(
    s: DB, admin: Admin, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[Contact]:
    return rows(
        s,
        "SELECT " + FIELDS + " FROM sms_contact ORDER BY created DESC,id LIMIT :n OFFSET :o",
        n=limit,
        o=offset,
    )


@router.post("/contacts/{contact_id}/review")
def review(contact_id: UUID, body: Decision, s: DB, admin: Admin) -> Contact:
    r = one(s, "SELECT * FROM sms_contact WHERE id=:i FOR UPDATE", i=contact_id)
    require(r, 404, "contact_unknown")
    require(
        r["state"] in {"pending", "paused"} and r["expiry"] > today(), 409, "new_consent_required"
    )
    require(r["creator"] != admin.id, 403, "second_reviewer_required")
    if body.approved:
        require(
            body.evidence_verified
            and r["phone_cipher"]
            and not one(s, "SELECT 1 FROM sms_optout WHERE phone_key=:k", k=r["phone_key"]),
            422,
            "consent_required",
        )
    new = one(
        s,
        "UPDATE sms_contact SET state=:v,reviewer=:u,changed=now() WHERE id=:i RETURNING " + FIELDS,
        v="active" if body.approved else "paused",
        u=admin.id,
        i=contact_id,
    )
    audit(s, admin.id, "contact_" + new["state"], contact_id)
    return Contact(**new)


@router.post("/contacts/{contact_id}/pause")
def pause(contact_id: UUID, s: DB, admin: Admin) -> OK:
    r = execute(
        s,
        "UPDATE sms_contact SET state='paused',changed=now() WHERE id=:i AND state='active'",
        i=contact_id,
    )
    require(r.rowcount, 409, "contact_unavailable")
    audit(s, admin.id, "contact_paused", contact_id)
    return OK()


@router.post("/opt-out")
def assisted_stop(body: Stop, s: DB, admin: Admin) -> OK:
    stop(s, phone_key(body.phone))
    audit(s, admin.id, "assisted_stop")
    return OK()


@router.post("/withdraw")
def withdraw(body: Withdraw, s: DB) -> OK:
    # Return the same response for missing codes to avoid revealing enrollment.
    row = one(s, "SELECT phone_key FROM sms_contact WHERE withdrawal_key=:k", k=digest(body.code))
    if row:
        stop(s, row["phone_key"])
    return OK()


@router.post("/inbound/opt-out")
def inbound(
    body: Stop, s: DB, token: Annotated[str | None, Header(alias="X-Gateway-Token")] = None
) -> OK:
    """Adapter for a contracted, authenticated inbound gateway. No enrollment via SMS."""
    require(authenticated(settings().sms_inbound_token, token), 401, "invalid_gateway")
    stop(s, phone_key(body.phone))
    return OK()


@router.post("/templates", status_code=201)
def template(body: Template, s: DB, admin: Admin) -> ID:
    require(
        one(
            s,
            "SELECT 1 FROM lesson WHERE id=:i AND reviewer IS NOT NULL AND valid_until>=:d",
            i=body.lesson,
            d=today(),
        ),
        422,
        "lesson_unavailable",
    )
    return ID(
        **one(
            s,
            "INSERT INTO sms_template(lesson,body,creator) VALUES(:lesson,:body,:u) RETURNING id",
            u=admin.id,
            **body.model_dump(),
        )
    )


@router.get("/templates")
def templates(
    s: DB, admin: Admin, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[TemplateInfo]:
    return rows(
        s,
        "SELECT id,lesson,body,active FROM sms_template ORDER BY id LIMIT :n OFFSET :o",
        n=limit,
        o=offset,
    )


@router.put("/templates/{template_id}")
def approve(template_id: UUID, approved: bool, s: DB, admin: Admin) -> OK:
    r = execute(
        s,
        """UPDATE sms_template t SET active=:a, reviewer=CASE WHEN :a THEN :u ELSE t.reviewer END
       FROM lesson l WHERE t.lesson=l.id AND t.id=:i AND (NOT :a OR (t.creator<>:u AND l.reviewer IS NOT NULL AND l.valid_until>=:d))""",
        a=approved,
        u=admin.id,
        i=template_id,
        d=today(),
    )
    require(r.rowcount, 409, "template_unavailable")
    audit(s, admin.id, "template_reviewed", template_id)
    return OK()


@router.get("/deliveries")
def deliveries(
    s: DB, admin: Admin, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[Delivery]:
    return rows(
        s,
        "SELECT id,day,mode,state,provider_status,template FROM sms_delivery ORDER BY created DESC,id LIMIT :n OFFSET :o",
        n=limit,
        o=offset,
    )


def apply_report(s, identifier, state, status):
    # Never downgrade a terminal delivery based on duplicate/out-of-order callback.
    if status in {"REJECTED_DND", "REJECTED_DESTINATION"}:
        row = one(
            s,
            "SELECT c.phone_key FROM sms_contact c JOIN sms_delivery d ON d.contact=c.id WHERE d.provider_id=:i AND d.mode='live' AND d.state IN ('sending','unknown','accepted')",
            i=identifier,
        )
        if row:
            stop(s, row["phone_key"])
    execute(
        s,
        """UPDATE sms_delivery SET state=:v,provider_status=:status,updated=now()
      WHERE mode='live' AND provider_id=:id AND state IN ('sending','unknown','accepted')
      AND (state<>'accepted' OR :v<>'unknown')""",
        id=identifier,
        v=state,
        status=status,
    )


@router.post("/nextsms/callback")
def callback(body: Callback, s: DB) -> OK:
    """Validate the configured provider token; handle delivery events idempotently."""
    require(
        authenticated(settings().nextsms_callback_token, body.token.get_secret_value()),
        401,
        "invalid_callback",
    )
    if body.messageId is None and body.status is None:
        return OK()
    identifier = str(body.messageId)
    require(
        re.fullmatch(r"[0-9]{1,32}", identifier)
        and body.status
        and re.fullmatch(r"[A-Z0-9_ ()-]{1,80}", body.status),
        422,
        "invalid_callback",
    )
    apply_report(s, identifier, delivery_state(body.status), body.status)
    return OK()


class Reply(Input):
    phone: Phone
    keyword: Literal["ACHA", "STOP", "PAUSE", "SITISHA", "HELP", "MSAADA"]


class ReplyResult(Input):
    action: Literal["stop", "pause", "help"]
    message: str


@router.post("/inbound/reply")
def inbound_reply(
    body: Reply, s: DB, token: Annotated[str | None, Header(alias="X-Gateway-Token")] = None
) -> ReplyResult:
    """Provider-neutral exact keywords only. No replies about a child's subscription or identity."""
    require(authenticated(settings().sms_inbound_token, token), 401, "invalid_gateway")
    if body.keyword in {"ACHA", "STOP"}:
        stop(s, phone_key(body.phone))
        return ReplyResult(action="stop", message="Ombi la kusitisha limepokelewa.")
    if body.keyword in {"PAUSE", "SITISHA"}:
        execute(
            s,
            "UPDATE sms_contact SET state='paused',changed=now() WHERE phone_key=:k AND state='active'",
            k=phone_key(body.phone),
        )
        return ReplyResult(action="pause", message="Ombi la kusitisha kwa muda limepokelewa.")
    # An adapter may display this fixed response; the service never sends a new outbound SMS.
    return ReplyResult(
        action="help",
        message="ACHA: sitisha ujumbe. SITISHA: simamisha kwa muda. Wasiliana na mratibu wako.",
    )
