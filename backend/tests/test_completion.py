import base64
import hashlib
from uuid import uuid4

import pyotp
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import SecretStr

from app.common import today
from app.db import settings


def test_onboarding(c, staff):
    a = staff(True)["headers"]
    username = "invite." + uuid4().hex
    r = c.post("/api/v1/admin/staff/invitations", headers=a, json={"username": username})
    assert r.status_code == 201, r.text
    token = r.json()["token"]
    pw = "only-in-tests-password-123"
    r = c.post("/api/v1/auth/invitations/setup", json={"token": token, "password": pw})
    assert r.status_code == 200, r.text
    otp = pyotp.TOTP(r.json()["otp_secret"]).now()
    assert c.post("/api/v1/auth/invitations/confirm", json={"token": token, "otp": otp}).is_success
    assert (
        c.post("/api/v1/auth/invitations/confirm", json={"token": token, "otp": otp}).status_code
        == 404
    )
    r = c.post("/api/v1/auth/login", json={"username": username, "password": pw, "otp": otp})
    assert r.is_success, r.text
    user = {"Authorization": "Bearer " + r.json()["access_token"]}
    me = c.get("/api/v1/auth/me", headers=user).json()
    assert not me["admin"]
    reset = c.post("/api/v1/admin/staff/" + me["id"] + "/recovery", headers=a)
    assert reset.status_code == 201, reset.text
    assert c.get("/api/v1/auth/me", headers=user).status_code == 401
    token = reset.json()["token"]
    r = c.post("/api/v1/auth/invitations/setup", json={"token": token, "password": pw + "new"})
    assert r.is_success, r.text
    otp = pyotp.TOTP(r.json()["otp_secret"]).now()
    assert c.post("/api/v1/auth/invitations/confirm", json={"token": token, "otp": otp}).is_success


def test_adjustment_calendar(c, school):
    path = school["url"] + "/inventory"

    def post(sub, data):
        return c.post(
            path + sub, json=data, headers={**school["matron"], "Idempotency-Key": str(uuid4())}
        )

    assert post("/movements", dict(day=str(today()), kind="opening", units=100)).is_success
    r = post("/adjustments", dict(kind="adjust_out", units=10, reason="count_error"))
    assert r.status_code == 201, r.text
    uri = path + "/adjustments/" + r.json()["id"] + "?approved=true"
    assert c.put(uri, headers=school["matron"]).status_code == 403
    assert c.put(uri, headers=school["head"]).is_success
    assert c.put(uri, headers=school["head"]).status_code == 409
    assert c.get(path + "/balance", headers=school["head"]).json()["stock"] == 90
    assert c.put(
        path + "/calendar", headers=school["head"], json=dict(day=str(today()), open=False)
    ).is_success
    assert c.get(path + "/calendar", headers=school["matron"]).json() == [
        dict(day=str(today()), open=False)
    ]


def test_signed_pack_and_body_limit(c, monkeypatch):
    key = Ed25519PrivateKey.generate()
    monkeypatch.setattr(
        settings(), "signing_key", SecretStr(base64.b64encode(key.private_bytes_raw()).decode())
    )
    r = c.get("/api/v1/packs/sw/manifest?audience=14-17")
    assert r.is_success, r.text
    data = r.json()
    payload = base64.b64decode(data["payload"])
    key.public_key().verify(base64.b64decode(data["signature"]), payload)
    assert hashlib.sha256(payload).hexdigest() == data["sha256"]
    assert c.post("/api/v1/rights/search", json={"query": "a" * 140000}).status_code == 413


def test_no_public_snapshot_for_small_pilot(c, staff):
    a = staff(True)["headers"]
    r = c.post("/api/v1/admin/impact/drafts", headers=a)
    assert r.status_code == 409, r.text
    assert c.get("/api/v1/public/impact").json()["outcomes"] is None
