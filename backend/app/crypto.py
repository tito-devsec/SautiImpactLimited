"""Encrypt new values with the current key; decrypt with an ordered rotation keyring."""

from cryptography.fernet import Fernet, MultiFernet

from .common import require
from .db import settings


def keyring(current, previous=None):
    require(current and current.get_secret_value(), 503, "encryption_unavailable")
    raw = [current.get_secret_value()]
    if previous:
        raw.extend(x.strip() for x in previous.get_secret_value().split(",") if x.strip())
    require(len(raw) <= 4, 503, "encryption_unavailable")
    try:
        return MultiFernet([Fernet(k) for k in raw])
    except ValueError:
        require(False, 503, "encryption_unavailable")


def staff_cipher():
    cfg = settings()
    return keyring(cfg.encryption_key, cfg.previous_encryption_keys)


def sms_cipher():
    cfg = settings()
    return keyring(cfg.sms_encryption_key, cfg.previous_sms_encryption_keys)
