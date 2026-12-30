import json
import logging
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
    version="0.1.0",
    responses={
        status: {"model": Problem, "description": label}
        for status, label in [
            (400, "Invalid operation"),
            (401, "Session required"),
            (403, "Insufficient permission"),
            (404, "Not found"),
            (409, "Conflicting state"),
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
