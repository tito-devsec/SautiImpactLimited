from fastapi.testclient import TestClient

from app.main import app


def test_health():
    with TestClient(app) as c:
        for route in ("/health", "/ready"):
            r = c.get(route)
            assert r.status_code == 200 and r.json() == {"status": "ok"}
            assert r.headers["cache-control"] == "no-store"
        r = c.get("/unknown")
        assert r.status_code == 404 and r.json()["request_id"] == r.headers["x-request-id"]
