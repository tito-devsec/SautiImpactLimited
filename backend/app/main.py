import hashlib
import hmac
import json
import logging
import os
import secrets
from time import monotonic
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException as HTTPError

from .db import engine, text
from .modules import (
    administration,
    analytics,
    auth,
    education,
    forecast,
    inventory,
    lessons,
    messaging,
    onboarding,
    organizations,
    partners,
    sms,
    sync,
    voice,
)


class Problem(BaseModel):
    code: str
    request_id: str


class Health(BaseModel):
    status: Literal["ok"]


app = FastAPI(
    title="Sauti Impact",
    version="0.2.0",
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
    return Health(status="ok")


app.include_router(auth.router)
app.include_router(organizations.router)
app.include_router(inventory.router)
app.include_router(forecast.router)
app.include_router(partners.router)
app.include_router(voice.router)
app.include_router(lessons.router)
app.include_router(education.router)
app.include_router(sms.router)
app.include_router(sync.router)
app.include_router(analytics.router)
app.include_router(administration.router)
app.include_router(messaging.router)
app.include_router(onboarding.router)


class BodyLimit:
    def __init__(self, app, limit=128 * 1024):
        self.app = app
        self.limit = limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            chunk = await receive()
            if chunk["type"] == "http.disconnect":
                return
            if len(body) + len(chunk.get("body", b"")) > self.limit:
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
    """Bounded per-process abuse guard. Ingress must also enforce distributed limits."""

    paths = {
        "/api/v1/auth/login",
        "/api/v1/auth/invitations/setup",
        "/api/v1/auth/invitations/confirm",
        "/api/v1/messaging/join",
        "/api/v1/messaging/withdraw",
        "/api/v1/voice",
        "/api/v1/voice/status",
        "/api/v1/rights/search",
    }

    def __init__(self, app):
        self.app = app
        self.key = secrets.token_bytes(32)
        self.window = int(monotonic() // 60)
        self.counts = {}

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] in self.paths:
            now = int(monotonic() // 60)
            if now != self.window:
                self.counts.clear()
                self.window = now
            peer = (scope.get("client") or ("unknown", 0))[0]
            subject = hmac.new(
                self.key, (peer + "|" + scope["path"]).encode(), hashlib.sha256
            ).digest()
            count = self.counts.get(subject, 0)
            if count >= 60 or (subject not in self.counts and len(self.counts) >= 10000):
                rid = uuid4().hex
                response = JSONResponse(
                    status_code=429,
                    content={"code": "retry_later", "request_id": rid},
                    headers={"Retry-After": "60", "Cache-Control": "no-store", "X-Request-ID": rid},
                )
                await response(scope, receive, send)
                return
            self.counts[subject] = count + 1
        await self.app(scope, receive, send)


app.add_middleware(PublicThrottle)
