"""Offline maintenance-window rewrapping. No secrets or plaintext emitted."""

import argparse

from cryptography.fernet import Fernet, InvalidToken

from .crypto import sms_cipher, staff_cipher
from .db import engine, execute, rows, settings

# Names are fixed here, never supplied by command-line arguments or user input.
TARGETS = (
    (
        "stakeholder",
        "SELECT id,profile_cipher AS value FROM stakeholder FOR UPDATE",
        "UPDATE stakeholder SET profile_cipher=:v WHERE id=:id",
        "staff",
    ),
    (
        "public_request",
        "SELECT id,payload_cipher AS value FROM public_request FOR UPDATE",
        "UPDATE public_request SET payload_cipher=:v WHERE id=:id",
        "staff",
    ),
    (
        "guardian_voice",
        "SELECT id,audio_cipher AS value FROM guardian_voice FOR UPDATE",
        "UPDATE guardian_voice SET audio_cipher=:v WHERE id=:id",
        "staff",
    ),
    (
        "safeguarding_case",
        "SELECT id,detail_cipher AS value FROM safeguarding_case FOR UPDATE",
        "UPDATE safeguarding_case SET detail_cipher=:v WHERE id=:id",
        "staff",
    ),
    (
        "event_rsvp",
        "SELECT id,support_cipher AS value FROM event_rsvp FOR UPDATE",
        "UPDATE event_rsvp SET support_cipher=:v WHERE id=:id",
        "staff",
    ),
    (
        "staff",
        "SELECT id,otp_secret AS value FROM staff FOR UPDATE",
        "UPDATE staff SET otp_secret=:v WHERE id=:id",
        "staff",
    ),
    (
        "staff_invite",
        "SELECT id,otp_secret AS value FROM staff_invite WHERE otp_secret IS NOT NULL FOR UPDATE",
        "UPDATE staff_invite SET otp_secret=:v WHERE id=:id",
        "staff",
    ),
    (
        "organization_mail",
        "SELECT org AS id,address_cipher AS value FROM organization_mail FOR UPDATE",
        "UPDATE organization_mail SET address_cipher=:v WHERE org=:id",
        "staff",
    ),
    (
        "sms_contact",
        "SELECT id,phone_cipher AS value FROM sms_contact WHERE phone_cipher IS NOT NULL FOR UPDATE",
        "UPDATE sms_contact SET phone_cipher=:v WHERE id=:id",
        "sms",
    ),
)


def rewrap(verify_only=False):
    cfg = settings()
    totals = {}
    with engine().begin() as conn:
        execute(conn, "SELECT pg_advisory_xact_lock(734223)")
        for table, select_sql, update_sql, group in TARGETS:
            current = cfg.encryption_key if group == "staff" else cfg.sms_encryption_key
            records = rows(conn, select_sql)
            if not records:
                totals[table] = 0
                continue
            if not current:
                raise ValueError("Configure current encryption keys")
            primary = Fernet(current.get_secret_value())
            ring = staff_cipher() if group == "staff" else sms_cipher()
            changed = 0
            for r in records:
                ciphertext = bytes(r["value"])
                try:
                    primary.decrypt(ciphertext)
                except InvalidToken:
                    if verify_only:
                        raise ValueError("Old or invalid ciphertext remains")
                    replacement = ring.rotate(ciphertext)
                    primary.decrypt(replacement)
                    execute(conn, update_sql, v=replacement, id=r["id"])
                    changed += 1
            totals[table] = changed
    return totals


def main():
    p = argparse.ArgumentParser(
        description="Stop writes and workers, back up keys and DB, then rotate ciphertext"
    )
    p.add_argument("--confirm-maintenance", action="store_true")
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    if not args.confirm_maintenance:
        p.error("Confirm maintenance window")
    print(rewrap(args.verify_only))


if __name__ == "__main__":
    main()
