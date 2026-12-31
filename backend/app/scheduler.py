"""Run independently of API instances. Jobs are idempotent across multiple replicas."""

import logging
import smtplib
import ssl
import time
from email.message import EmailMessage
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from .common import today
from .crypto import staff_cipher
from .db import engine, execute, one, settings
from .modules.notifications import Address

log = logging.getLogger("sauti.scheduler")
INBOX_SQL = """
WITH events AS (
  SELECT i.ngo org,'need_approved' kind,n.id object_id,'initial' event_key
  FROM need n JOIN invitation i ON n.id=i.need_id JOIN organization school ON school.id=n.school
  WHERE n.approved AND NOT n.cancelled AND n.due>=:day AND school.verified
  UNION ALL
  SELECT n.school,'pledge_added',p.id,'initial'
  FROM pledge p JOIN need n ON n.id=p.need_id JOIN organization ngo ON ngo.id=p.ngo
  WHERE p.eta>=:day AND NOT p.cancelled AND NOT n.cancelled AND ngo.verified
  UNION ALL
  SELECT recipient.org,CASE WHEN p.eta<:day THEN 'delivery_overdue'
    WHEN n.kind='workshop' THEN 'visit_due' ELSE 'delivery_due' END,
    p.id,cast(p.eta AS text)
  FROM pledge p JOIN need n ON n.id=p.need_id
  JOIN organization school ON school.id=n.school JOIN organization ngo ON ngo.id=p.ngo
  CROSS JOIN LATERAL (VALUES (n.school),(p.ngo)) recipient(org)
  WHERE NOT p.cancelled AND NOT n.cancelled AND p.received<p.units
    AND p.eta BETWEEN :day-7 AND :day+2 AND school.verified AND ngo.verified
  UNION ALL
  SELECT i.ngo,'need_cancelled',n.id,'initial'
  FROM need n JOIN invitation i ON i.need_id=n.id WHERE n.cancelled AND n.approved AND n.due>=:day-7
  UNION ALL
  SELECT n.school,'pledge_cancelled',p.id,'initial'
  FROM pledge p JOIN need n ON n.id=p.need_id WHERE p.cancelled AND p.eta>=:day-7
  UNION ALL
  SELECT p.ngo,'pledge_completed',p.id,'initial'
  FROM pledge p WHERE p.received=p.units AND p.eta>=:day-7
)
INSERT INTO notification(org,kind,object_id,event_key)
SELECT e.org,e.kind,e.object_id,e.event_key FROM events e
JOIN organization o ON o.id=e.org
WHERE o.verified AND NOT EXISTS (
  SELECT 1 FROM notification n WHERE n.org=e.org AND n.kind=e.kind AND n.object_id=e.object_id AND n.event_key=e.event_key)
ORDER BY e.object_id,e.kind LIMIT 1000
ON CONFLICT DO NOTHING
"""


def mark(s, name):
    execute(
        s,
        "INSERT INTO job_status(name) VALUES(:n) ON CONFLICT(name) DO UPDATE SET last_success=now()",
        n=name,
    )


def generate(day=None):
    with engine().begin() as s:
        if not one(s, "SELECT pg_try_advisory_xact_lock(734221) locked")["locked"]:
            return 0
        count = execute(s, INBOX_SQL, day=day or today()).rowcount
        mark(s, "notification_generation")
        # Daily maintenance guarded by the same cluster-wide lock.
        last = one(s, "SELECT last_success FROM job_status WHERE name='retention'")
        now = one(s, "SELECT now() t")["t"]
        if (
            not last
            or last["last_success"].astimezone(ZoneInfo("Africa/Dar_es_Salaam")).date()
            != now.astimezone(ZoneInfo("Africa/Dar_es_Salaam")).date()
        ):
            execute(s, "SELECT public.sauti_retention()")
            execute(
                s,
                "DELETE FROM poll_ticket t USING priority_poll p WHERE p.id=t.poll AND (p.cancelled OR p.closes<:d OR t.expires<=now())",
                d=today(),
            )
            execute(
                s,
                "DELETE FROM poll_claim c USING priority_poll p WHERE p.id=c.poll AND p.closes<CAST(:d AS date)-30",
                d=today(),
            )
            execute(
                s,
                """DELETE FROM public_request WHERE (status IN ('declined','closed','approved') AND updated<now()-interval '90 days') OR (partner IS NULL AND created<now()-interval '180 days')""",
            )
            execute(s, "DELETE FROM portal_session WHERE expires<=now()")
            execute(s, "DELETE FROM portal_notice WHERE created<now()-interval '90 days'")
            execute(
                s,
                "DELETE FROM guardian_voice v USING learner_profile l WHERE l.id=v.learner_id AND (v.created<now()-interval '30 days' OR NOT l.active OR l.consent_until<:d)",
                d=today(),
            )
            expired = one(
                s,
                "SELECT 1 FROM event_rsvp r JOIN accessible_event e ON e.id=r.event_id JOIN learner_profile l ON l.id=r.learner_id WHERE NOT r.support_erased AND (e.starts_at<now()-interval '30 days' OR NOT l.active OR l.consent_until<:d) LIMIT 1",
                d=today(),
            )
            if expired:
                execute(
                    s,
                    "UPDATE event_rsvp r SET support_cipher=:empty,support_erased=true FROM accessible_event e,learner_profile l WHERE e.id=r.event_id AND l.id=r.learner_id AND NOT r.support_erased AND (e.starts_at<now()-interval '30 days' OR NOT l.active OR l.consent_until<:d)",
                    empty=staff_cipher().encrypt(b"[]"),
                    d=today(),
                )
            mark(s, "retention")
        execute(s, "DELETE FROM participation_link WHERE expires<=now()")
        execute(s, "DELETE FROM adult_challenge WHERE expires<=now()")
        execute(s, "DELETE FROM adult_binding WHERE application IS NULL AND account IS NULL")
        execute(s, "DELETE FROM verification_budget WHERE day<current_date-2")
        execute(s, "DELETE FROM request_budget WHERE minute<floor(extract(epoch from now())/60)-10")
        execute(
            s,
            "UPDATE notification SET email_state='unknown',email_changed=now() WHERE email_state='sending' AND email_changed<now()-interval '5 minutes'",
        )
        execute(
            s,
            "UPDATE notification SET email_state='skipped',email_changed=now() WHERE email_state='pending' AND created<now()-interval '2 days'",
        )
        return count


def validate_mail(cfg):
    if cfg.email_mode == "live":
        if not (
            cfg.email_live_approved
            and cfg.smtp_host
            and cfg.smtp_username
            and cfg.smtp_password
            and cfg.smtp_password.get_secret_value()
        ):
            raise ValueError("Configure and approve SMTP before live delivery")
        Address(email=cfg.smtp_sender)


def claim(cfg):
    if cfg.email_mode == "disabled":
        return None
    with Session(engine()) as s, s.begin():
        execute(s, "SELECT pg_advisory_xact_lock(734222)")
        used = one(
            s,
            "SELECT count(*) n FROM notification WHERE email_state IN ('sending','sent','unknown','tested') AND email_changed>=date_trunc('day',now() AT TIME ZONE 'Africa/Dar_es_Salaam') AT TIME ZONE 'Africa/Dar_es_Salaam'",
        )["n"]
        if used >= cfg.email_daily_limit:
            return None
        row = one(
            s,
            """SELECT n.id FROM notification n JOIN organization_mail m ON m.org=n.org
        JOIN organization o ON o.id=n.org WHERE n.email_state='pending' AND n.created>=now()-interval '2 days'
        AND m.enabled AND o.verified ORDER BY n.created,n.id LIMIT 1 FOR UPDATE OF n SKIP LOCKED""",
        )
        if row:
            execute(
                s,
                "UPDATE notification SET email_state='sending',email_changed=now() WHERE id=:i",
                i=row["id"],
            )
            return row["id"]
        return None


def smtp_send(cfg, recipient, identifier):
    # Only fixed operational text: no school name, student details, sensitive data or access tokens.
    msg = EmailMessage()
    msg["From"] = cfg.smtp_sender
    msg["To"] = recipient
    msg["Subject"] = "Sauti Impact - taarifa mpya"
    msg["Message-ID"] = f"<{UUID(str(identifier))}@sauti-impact.invalid>"
    msg.set_content(
        "Una taarifa mpya ya taasisi. Ingia kwenye mfumo wa Sauti Impact kupitia anwani unayoifahamu.\nYou have a new institutional notification. Sign in through your usual Sauti Impact address."
    )
    with smtplib.SMTP_SSL(
        cfg.smtp_host, cfg.smtp_port, timeout=10, context=ssl.create_default_context()
    ) as smtp:
        smtp.login(cfg.smtp_username, cfg.smtp_password.get_secret_value())
        smtp.send_message(msg)


def deliver(identifier, cfg, transport=smtp_send):
    with Session(engine()) as s, s.begin():
        row = one(
            s,
            """SELECT n.id,m.address_cipher,m.enabled,o.verified FROM notification n
        JOIN organization_mail m ON m.org=n.org JOIN organization o ON o.id=n.org
        WHERE n.id=:i AND n.email_state='sending' FOR UPDATE OF n,m,o""",
            i=identifier,
        )
        state = "skipped"
        if row and row["enabled"] and row["verified"]:
            if cfg.email_mode == "test":
                state = "tested"  # No network call, no email address disclosed.
            elif cfg.email_mode == "live":
                try:
                    transport(
                        cfg,
                        staff_cipher().decrypt(bytes(row["address_cipher"])).decode(),
                        identifier,
                    )
                    state = "sent"
                except (OSError, smtplib.SMTPException):
                    # A response can be lost after an SMTP server accepted the message.
                    state = "unknown"
        execute(
            s,
            "UPDATE notification SET email_state=:v,email_changed=now() WHERE id=:i AND email_state='sending'",
            v=state,
            i=identifier,
        )
        return state


def cycle(cfg):
    validate_mail(cfg)
    n = generate()
    for _ in range(50):
        identifier = claim(cfg)
        if not identifier:
            break
        deliver(identifier, cfg)
    with engine().begin() as s:
        mark(s, "scheduler")
    return n


def main():
    logging.basicConfig(level=logging.INFO)
    cfg = settings()
    validate_mail(cfg)
    while True:
        try:
            log.info("scheduler generated %s institution notifications", cycle(cfg))
        except Exception as exc:
            log.error("scheduler failed: %s", type(exc).__name__)
        time.sleep(cfg.scheduler_interval)


if __name__ == "__main__":
    main()
