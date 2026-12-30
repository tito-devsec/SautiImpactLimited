"""Shared fixed-window budgets. Independent transaction preserves failures' attempt cost."""

import hashlib
import hmac
import secrets

from .db import engine, one, settings

DEVELOPMENT_KEY = secrets.token_bytes(32)


def consume(peer, path):
    cfg = settings()
    key = (
        cfg.rate_limit_key.get_secret_value().encode()
        if cfg.rate_limit_key and len(cfg.rate_limit_key.get_secret_value()) >= 32
        else DEVELOPMENT_KEY
    )
    if cfg.environment == "production" and (
        not cfg.rate_limit_key or len(cfg.rate_limit_key.get_secret_value()) < 32
    ):
        raise ValueError("Configure a cluster-wide rate key")
    subject = hmac.new(key, (peer + "|" + path).encode(), hashlib.sha256).hexdigest()
    with engine().begin() as s:
        # Increment a cluster-wide budget first; cap distinct subjects per minute.
        def add(k):
            return one(
                s,
                """INSERT INTO request_budget(minute,subject,attempts)
              VALUES(floor(extract(epoch FROM now())/60),:k,1)
              ON CONFLICT(minute,subject) DO UPDATE SET attempts=least(request_budget.attempts+1,1000000)
              RETURNING attempts""",
                k=k,
            )["attempts"]

        if add("global") > 10000:
            return False
        return add(subject) <= (
            min(10, cfg.rate_limit_per_minute)
            if path == "/api/v1/admin/media"
            else cfg.rate_limit_per_minute
        )
