"""Run one worker or horizontally with a serialized daily reservation budget.

Never retry an uncertain outbound send. Recover its status using the unique
reference instead. A worker crash after reservation cannot create a second
delivery for that contact and day.
"""

import logging
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from .db import engine, execute, one, rows, settings
from .integrations.nextsms import NextSMS, ProviderFailure
from .modules.messaging import PLAIN, apply_report, contact_cipher

EAT = ZoneInfo("Africa/Dar_es_Salaam")
log = logging.getLogger("sauti.sms")


def validate_config(cfg):
    if cfg.sms_mode == "disabled":
        return
    if (
        not cfg.nextsms_api_token
        or not cfg.nextsms_api_token.get_secret_value()
        or not re.fullmatch(r"[A-Za-z0-9 ]{1,11}", cfg.nextsms_sender)
    ):
        raise ValueError("Set NEXT-SMS token and approved sender")
    if not re.fullmatch(r"0[67][0-9]{8}", cfg.sms_stop_number):
        raise ValueError("Configure and staff a Tanzanian support number")
    if (
        not cfg.sms_phone_key
        or len(cfg.sms_phone_key.get_secret_value()) < 32
        or not cfg.sms_encryption_key
    ):
        raise ValueError("Configure dedicated contact keys")
    if cfg.sms_mode == "test" and not re.fullmatch(r"255[67][0-9]{8}", cfg.nextsms_test_recipient):
        raise ValueError("Use an operator-owned test recipient")
    if cfg.sms_mode == "live":
        if (
            not cfg.sms_live_approved
            or not cfg.nextsms_callback_token
            or len(cfg.nextsms_callback_token.get_secret_value()) < 32
        ):
            raise ValueError("Live mode requires approval and a strong callback token")
        if (
            cfg.nextsms_callback_token.get_secret_value()
            == cfg.nextsms_api_token.get_secret_value()
        ):
            raise ValueError("Use separate provider and callback secrets")


def eligible_time(now, cfg):
    return now.astimezone(EAT).hour == cfg.sms_hour


def reserve(cfg, now):
    if cfg.sms_mode == "disabled" or not eligible_time(now, cfg):
        return None
    day = now.astimezone(EAT).date()
    with Session(engine()) as s, s.begin():
        # All workers consult the same daily limit in a committed transaction.
        execute(s, "SELECT pg_advisory_xact_lock(734219)")
        used = one(s, "SELECT count(*) n FROM sms_delivery WHERE day=:day", day=day)["n"]
        if used >= cfg.sms_daily_limit:
            return None
        row = one(
            s,
            """
        SELECT c.id contact,t.id template FROM sms_contact c
        JOIN LATERAL (
          SELECT t.id FROM sms_template t JOIN lesson l ON l.id=t.lesson
          WHERE t.active AND l.reviewer IS NOT NULL AND l.valid_until>=:day
          AND l.audience=c.audience AND l.locale=c.locale AND l.topic=ANY(c.topics)
          AND NOT EXISTS(SELECT 1 FROM sms_delivery d WHERE d.contact=c.id AND d.template=t.id AND
               d.mode=:mode AND d.state <> 'cancelled')
          ORDER BY l.topic,t.id LIMIT 1
        ) t ON true
        WHERE c.state='active' AND c.reviewer IS NOT NULL AND c.expiry>=:day AND c.phone_cipher IS NOT NULL
        AND NOT EXISTS(SELECT 1 FROM sms_optout x WHERE x.phone_key=c.phone_key)
        AND NOT EXISTS(SELECT 1 FROM sms_delivery d WHERE d.contact=c.id AND d.day=:day)
        ORDER BY c.created,c.id LIMIT 1 FOR UPDATE OF c SKIP LOCKED
        """,
            day=day,
            mode=cfg.sms_mode,
        )
        if row:
            return one(
                s,
                "INSERT INTO sms_delivery(contact,template,day,mode,state) VALUES(:contact,:template,:day,:mode,'sending') RETURNING id",
                **row,
                day=day,
                mode=cfg.sms_mode,
            )["id"]
        return None


def send_reserved(identifier, provider, cfg, now):
    with Session(engine()) as s, s.begin():
        # Hold the contact lock while the provider accepts the message. A revocation
        # committed before this lock is acquired prevents sharing the number.
        row = one(
            s,
            """SELECT d.*,c.state contact_state,c.phone_cipher,c.phone_key,c.expiry,
           c.reviewer,c.topics,c.audience,c.locale,t.body,t.active,l.reviewer lesson_reviewer,l.valid_until,
           l.topic,l.audience lesson_audience,l.locale lesson_locale
           FROM sms_delivery d JOIN sms_contact c ON c.id=d.contact
           JOIN sms_template t ON t.id=d.template JOIN lesson l ON l.id=t.lesson
           WHERE d.id=:i AND d.state='sending' FOR UPDATE OF d,c,t,l""",
            i=identifier,
        )
        if not row:
            return False
        day = now.astimezone(EAT).date()
        if (
            row["day"] != day
            or not eligible_time(now, cfg)
            or row["mode"] != cfg.sms_mode
            or cfg.sms_mode == "disabled"
            or row["contact_state"] != "active"
            or not row["reviewer"]
            or not row["phone_cipher"]
            or row["expiry"] < day
            or not row["active"]
            or not row["lesson_reviewer"]
            or row["valid_until"] < day
            or row["topic"] not in row["topics"]
            or row["audience"] != row["lesson_audience"]
            or row["locale"] != row["lesson_locale"]
            or one(s, "SELECT 1 FROM sms_optout WHERE phone_key=:k", k=row["phone_key"])
        ):
            execute(
                s,
                "UPDATE sms_delivery SET state='cancelled',updated=now() WHERE id=:i",
                i=identifier,
            )
            return False
        suffix = (" ACHA: piga " if row["locale"] == "sw" else " STOP: call ") + cfg.sms_stop_number
        message = row["body"] + suffix
        if len(message) > 160 or not PLAIN.fullmatch(message):
            execute(
                s,
                "UPDATE sms_delivery SET state='cancelled',updated=now() WHERE id=:i",
                i=identifier,
            )
            return False
        try:
            result = provider.send(
                cfg.nextsms_test_recipient
                if row["mode"] == "test"
                else contact_cipher().decrypt(bytes(row["phone_cipher"])).decode(),
                message,
                str(identifier),
                row["mode"],
            )
        except ProviderFailure:
            execute(
                s, "UPDATE sms_delivery SET state='unknown',updated=now() WHERE id=:i", i=identifier
            )
            return False
        execute(
            s,
            "UPDATE sms_delivery SET state=:state,provider_id=:pid,provider_status=:status,updated=now() WHERE id=:i",
            state=result.state,
            pid=result.message_id,
            status=result.status,
            i=identifier,
        )
        # Respect carrier-level DND or unsubscribe before any later lesson.
        if row["mode"] == "live" and result.status in {"REJECTED_DND", "REJECTED_DESTINATION"}:
            execute(
                s,
                "INSERT INTO sms_optout(phone_key) VALUES(:k) ON CONFLICT DO NOTHING",
                k=row["phone_key"],
            )
            execute(
                s,
                "UPDATE sms_contact SET state='revoked',phone_cipher=NULL,changed=now() WHERE id=:i",
                i=row["contact"],
            )
        return result.state in {"accepted", "tested", "delivered"}


def reconcile(provider):
    with Session(engine()) as s, s.begin():
        pending = rows(
            s,
            """SELECT id,provider_id FROM sms_delivery WHERE mode='live'
        AND state IN ('sending','unknown','accepted') AND updated<now()-interval '2 minutes'
        AND created>=now()-interval '30 days' ORDER BY updated LIMIT 50""",
        )
    for row in pending:
        try:
            result = provider.report(str(row["id"]), row["provider_id"])
        except ProviderFailure:
            result = None
        with Session(engine()) as s, s.begin():
            if result and result.message_id:
                execute(
                    s,
                    "UPDATE sms_delivery SET provider_id=:pid WHERE id=:i AND provider_id IS NULL AND state IN ('sending','unknown')",
                    pid=result.message_id,
                    i=row["id"],
                )
                apply_report(s, result.message_id, result.state, result.status)
            execute(
                s,
                "UPDATE sms_delivery SET state=CASE WHEN state='sending' THEN 'unknown' ELSE state END,updated=now() WHERE id=:i AND state IN ('sending','unknown','accepted')",
                i=row["id"],
            )


def run_cycle(provider, cfg, now=None, max_jobs=50):
    validate_config(cfg)
    if cfg.sms_mode == "disabled":
        return 0
    fixed_time = now
    if cfg.sms_mode == "live":
        reconcile(provider)
    count = 0
    for _ in range(max_jobs):
        when = fixed_time or datetime.now(EAT)
        identifier = reserve(cfg, when)
        if not identifier:
            break
        count += int(send_reserved(identifier, provider, cfg, fixed_time or datetime.now(EAT)))
    return count


def main():
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    cfg = settings()
    validate_config(cfg)
    if cfg.sms_mode == "disabled":
        log.info("SMS worker disabled")
        return
    provider = NextSMS(cfg.nextsms_api_token.get_secret_value(), cfg.nextsms_sender)
    try:
        while True:
            try:
                count = run_cycle(provider, cfg)
                from .scheduler import mark

                with engine().begin() as conn:
                    mark(conn, "sms_worker")
                log.info("sms cycle completed, accepted or validated: %s", count)
            except Exception as exc:
                log.error("sms cycle failed: %s", type(exc).__name__)
            time.sleep(cfg.sms_worker_interval)
    finally:
        provider.close()


if __name__ == "__main__":
    main()
