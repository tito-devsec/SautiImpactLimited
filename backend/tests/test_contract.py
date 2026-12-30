import json

from openapi_spec_validator import validate

from app.contract import root
from app.main import app


def test_contract_and_access(c):
    schema = json.loads((root / "openapi.json").read_text(encoding="utf8"))
    assert schema == app.openapi()
    validate(schema)
    public = {
        "/health",
        "/media/{filename}",
        "/ready",
        "/api/v1/auth/login",
        "/api/v1/portal/login",
        "/api/v1/auth/invitations/setup",
        "/api/v1/auth/invitations/confirm",
        "/api/v1/packs/{locale}/manifest",
        "/api/v1/public/impact",
        "/api/v1/voice",
        "/api/v1/voice/status",
        "/api/v1/packs/{locale}",
        "/api/v1/rights/search",
        "/api/v1/messaging/withdraw",
        "/api/v1/messaging/join",
        "/api/v1/messaging/nextsms/callback",
        "/api/v1/messaging/inbound/opt-out",
        "/api/v1/messaging/inbound/reply",
    }
    for path, methods in schema["paths"].items():
        for op in methods.values():
            assert bool(op.get("security")) == (path not in public)
            assert "422" in op["responses"]
