from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app, configure_browser_access


def test_production_api_hosts():
    schema = app.openapi()
    assert {s["url"] for s in schema["servers"]} == {
        "/",
        "https://api.sautiimpact.org",
        "https://api.sautiimpact.co.tz",
    }
    assert "/api/v1/auth/workspace-login" in schema["paths"]
    assert "/health" in schema["paths"]


def test_browser_origins():
    service = FastAPI()
    configure_browser_access(service, "sautiimpact.org")

    @service.get("/health")
    def health():
        return {"status": "ok"}

    with TestClient(service) as client:
        preflight = {
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization,Content-Type,Idempotency-Key",
        }
        for origin in ("https://sautiimpact.org", "https://sautiimpact.co.tz"):
            headers = {"Origin": origin, **preflight}
            r = client.options("/api/v1/auth/login", headers=headers)
            assert r.status_code == 200
            assert r.headers["access-control-allow-origin"] == origin
            assert "access-control-allow-credentials" not in r.headers
            r = client.get("/health", headers={"Origin": origin})
            assert r.headers["access-control-allow-origin"] == origin
            assert "X-Request-ID" in r.headers["access-control-expose-headers"]
            headers["Access-Control-Request-Headers"] = "X-Gateway-Token"
            assert client.options("/health", headers=headers).status_code == 400
        for origin in ("http://sautiimpact.org", "https://other.example", "null"):
            r = client.options("/health", headers={"Origin": origin, **preflight})
            assert r.status_code == 400
            assert "access-control-allow-origin" not in r.headers
    staging = FastAPI()
    configure_browser_access(staging, "staging.example.org")
    assert not staging.user_middleware
