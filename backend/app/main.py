import json
import logging
import os
from time import monotonic
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException as HTTPError

from .common import require
from .db import engine, settings, text
from .modules import (
    administration,
    analytics,
    auth,
    early_years,
    education,
    events,
    forecast,
    identity,
    inclusion,
    inventory,
    learning,
    lessons,
    media,
    menstrual,
    messaging,
    notifications,
    onboarding,
    organizations,
    outreach,
    participation,
    partners,
    polls,
    safety,
    school_access,
    sms,
    sync,
    voice,
    workspaces,
)


class Problem(BaseModel):
    code: str
    request_id: str


class Health(BaseModel):
    status: Literal["ok"]


app = FastAPI(
    title="Sauti Impact",
    version="0.3.0",
    # Keep interactive development docs pointed at their local server by default.
    servers=[
        {"url": "/", "description": "Same origin (local development or website proxy)"},
        {"url": "https://api.sautiimpact.org", "description": "Primary production API"},
        {"url": "https://api.sautiimpact.co.tz", "description": "Tanzania production API"},
    ],
    docs_url=None if os.getenv("ENVIRONMENT") == "production" else "/docs",
    redoc_url=None if os.getenv("ENVIRONMENT") == "production" else "/redoc",
    openapi_url=None if os.getenv("ENVIRONMENT") == "production" else "/openapi.json",
    responses={
        status: {"model": Problem, "description": label}
        for status, label in [
            (400, "Invalid operation"),
            (401, "Session required"),
            (403, "Insufficient permission"),
            (404, "Not found"),
            (409, "Conflicting state"),
            (413, "Request too large"),
            (422, "Invalid input"),
            (429, "Rate limited"),
            (500, "Internal error"),
            (503, "Service unavailable"),
        ]
    },
)
log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def response_headers(request: Request, call_next):
    request.state.request_id = uuid4().hex
    start = monotonic()
    try:
        response = await call_next(request)
    except Exception as exc:
        log.error(
            json.dumps(
                {
                    "event": "internal_error",
                    "type": type(exc).__name__,
                    "id": request.state.request_id,
                }
            )
        )
        response = error(request, 500, "internal_error")
    response.headers.update(
        {
            "X-Request-ID": request.state.request_id,
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
        }
    )
    log.info(
        json.dumps(
            {
                "id": request.state.request_id,
                "route": getattr(request.scope.get("route"), "path", "unknown"),
                "status": response.status_code,
                "ms": round((monotonic() - start) * 1000),
            }
        )
    )
    return response


def error(req, status, code):
    return JSONResponse(
        status_code=status, content={"code": code, "request_id": req.state.request_id}
    )


@app.exception_handler(HTTPError)
async def problem(request, exc):
    return error(
        request, exc.status_code, exc.detail if isinstance(exc, HTTPException) else "http_error"
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return error(request, 422, "invalid_input")


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return error(request, 409, "constraint_violation")


@app.exception_handler(OperationalError)
async def unavailable(request, exc):
    return error(request, 503, "database_unavailable")


@app.get("/health", tags=["system"])
def health() -> Health:
    return Health(status="ok")


@app.get("/ready", tags=["system"])
def readiness() -> Health:
    with engine().connect() as c:
        c.execute(text("select 1"))
        cfg = settings()
        if cfg.environment == "production":
            from .crypto import staff_cipher

            staff_cipher()
            require(
                cfg.rate_limit_key and len(cfg.rate_limit_key.get_secret_value()) >= 32,
                503,
                "rate_key_unavailable",
            )
            role = (
                c.execute(
                    text("SELECT rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user")
                )
                .mappings()
                .one()
            )
            require(not role["rolsuper"] and not role["rolbypassrls"], 503, "unsafe_database_role")
    return Health(status="ok")


app.include_router(auth.router)
app.include_router(identity.router)
app.include_router(organizations.router)
app.include_router(inventory.router)
app.include_router(forecast.router)
app.include_router(partners.router)
app.include_router(outreach.router)
app.include_router(voice.router)
app.include_router(workspaces.router)
app.include_router(polls.router)
app.include_router(participation.router)
app.include_router(lessons.router)
app.include_router(education.router)
app.include_router(sms.router)
app.include_router(sync.router)
app.include_router(analytics.router)
app.include_router(inclusion.router)
app.include_router(administration.router)
app.include_router(messaging.router)
app.include_router(onboarding.router)
app.include_router(notifications.router)
app.include_router(media.router)
app.include_router(school_access.router)
app.include_router(events.router)
app.include_router(menstrual.router)
app.include_router(safety.router)
app.include_router(early_years.router)
app.include_router(learning.router)


class BodyLimit:
    def __init__(self, app, limit=128 * 1024):
        self.app = app
        self.limit = limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit = (
            7_000_000
            if scope["path"] == "/api/v1/admin/media" and scope["method"] == "POST"
            else 800_000
            if scope["path"] == "/api/v1/early-years/guardian/voice" and scope["method"] == "POST"
            else self.limit
        )
        body = bytearray()
        while True:
            chunk = await receive()
            if chunk["type"] == "http.disconnect":
                return
            if len(body) + len(chunk.get("body", b"")) > limit:
                rid = uuid4().hex
                response = JSONResponse(
                    status_code=413,
                    content={"code": "request_too_large", "request_id": rid},
                    headers={
                        "X-Request-ID": rid,
                        "Cache-Control": "no-store",
                        "X-Content-Type-Options": "nosniff",
                    },
                )
                await response(scope, receive, send)
                return
            body.extend(chunk.get("body", b""))
            if not chunk.get("more_body", False):
                break
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


app.add_middleware(BodyLimit)


class PublicThrottle:
    """Shared PostgreSQL limits; fail closed when the budget store is unavailable."""

    paths = {
        "/api/v1/auth/login",
        "/api/v1/auth/challenge",
        "/api/v1/auth/verify",
        "/api/v1/auth/apply",
        "/api/v1/auth/complete",
        "/api/v1/auth/workspace-login",
        "/api/v1/public/contact",
        "/api/v1/public/pilot-applications",
        "/api/v1/public/partnership-inquiries",
        "/api/v1/public/partner-applications",
        "/api/v1/public/event-requests",
        "/api/v1/auth/invitations/setup",
        "/api/v1/auth/invitations/confirm",
        "/api/v1/messaging/join",
        "/api/v1/messaging/withdraw",
        "/api/v1/voice",
        "/api/v1/voice/ballot",
        "/api/v1/voice/status",
        "/api/v1/participation/inspect",
        "/api/v1/participation/submit",
        "/api/v1/rights/search",
        "/api/v1/messaging/nextsms/callback",
        "/api/v1/messaging/inbound/opt-out",
        "/api/v1/messaging/inbound/reply",
        "/api/v1/admin/media",
    }

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and (
            scope["path"] in self.paths or scope["path"].startswith("/media/")
        ):
            from starlette.concurrency import run_in_threadpool

            from .limits import consume

            peer = (scope.get("client") or ("unknown", 0))[0]
            route = "/media" if scope["path"].startswith("/media/") else scope["path"]
            try:
                allowed = await run_in_threadpool(consume, peer, route)
                status, code = 429, "retry_later"
            except Exception:
                allowed = False
                status, code = 503, "budget_unavailable"
            if not allowed:
                rid = uuid4().hex
                response = JSONResponse(
                    status_code=status,
                    content={"code": code, "request_id": rid},
                    headers={"Retry-After": "60", "Cache-Control": "no-store", "X-Request-ID": rid},
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


app.add_middleware(PublicThrottle)


def configure_browser_access(application: FastAPI, domain: str):
    """Keep staging and local deployments same-origin. Gateway secrets are server-only."""
    if domain != "sautiimpact.org":
        return
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["https://sautiimpact.org", "https://sautiimpact.co.tz"],
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "Range"],
        expose_headers=["X-Request-ID", "Retry-After", "Content-Range", "Accept-Ranges"],
    )


configure_browser_access(app, os.getenv("SAUTI_DOMAIN", ""))
