"""Non-destructive HTTP regression probes against an explicitly local, disposable test API."""

import argparse
from urllib.parse import urlsplit
from uuid import uuid4

import httpx


def local_url(value):
    u = urlsplit(value)
    if (
        u.scheme != "http"
        or u.hostname not in {"127.0.0.1", "localhost"}
        or u.username
        or u.password
        or u.path
        or u.query
        or u.fragment
    ):
        raise ValueError("Only loopback HTTP origins allowed")
    return value


def run(base, production=True):
    with httpx.Client(
        base_url=local_url(base), timeout=10, follow_redirects=False, trust_env=False
    ) as c:
        cases = [
            ("GET", "/health", {}, 200),
            ("GET", "/ready", {}, 200),
            ("GET", "/api/v1/auth/me", {}, 401),
            (
                "GET",
                "/api/v1/auth/me",
                {"headers": {"Authorization": "Bearer random-invalid-token"}},
                401,
            ),
            ("GET", "/api/v1/admin/operations", {}, 401),
            ("GET", f"/api/v1/organizations/{uuid4()}/notifications", {}, 401),
            (
                "POST",
                "/api/v1/auth/login",
                {
                    "json": {
                        "username": "x' OR 1=1--",
                        "password": "synthetic-password",
                        "otp": "123456",
                    }
                },
                422,
            ),
            ("POST", "/api/v1/rights/search", {"json": {"query": "a" * 140000}}, 413),
            (
                "POST",
                "/api/v1/messaging/inbound/reply",
                {"json": {"phone": "0700000000", "keyword": "STOP"}},
                401,
            ),
            ("GET", "/media/not-a-file", {}, 404),
        ]
        if production:
            cases.append(("GET", "/docs", {}, 404))
        for method, path, kwargs, expected in cases:
            r = c.request(method, path, **kwargs)
            if r.status_code != expected:
                raise RuntimeError(f"{method} {path}: expected {expected}, got {r.status_code}")
            if path != "/docs" and "no-store" not in r.headers.get("Cache-Control", ""):
                raise RuntimeError("Missing cache protection")
            if r.status_code >= 400 and any(
                x in r.text.lower() for x in ("traceback", "psycopg.errors", "sqlalchemy.exc")
            ):
                raise RuntimeError("Internal implementation details leaked")
        print(f"{len(cases)} live HTTP security probes passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://127.0.0.1:8000")
    p.add_argument("--development", action="store_true")
    a = p.parse_args()
    run(a.base, not a.development)
