"""Explicit operator-only NEXT-SMS sandbox probe; never sends live messages."""

from uuid import uuid4

from .db import settings
from .integrations.nextsms import NextSMS
from .sms_worker import validate_config


def main():
    cfg = settings()
    if cfg.sms_mode != "test":
        raise SystemExit("Set SMS_MODE=test with an operator-owned test recipient")
    validate_config(cfg)
    provider = NextSMS(cfg.nextsms_api_token.get_secret_value(), cfg.nextsms_sender)
    try:
        result = provider.send(
            cfg.nextsms_test_recipient, "Sauti integration test", str(uuid4()), "test"
        )
        if result.state != "tested":
            raise SystemExit("NEXT-SMS test rejected")
        print("NEXT-SMS sandbox request validated")
    finally:
        provider.close()


if __name__ == "__main__":
    main()
