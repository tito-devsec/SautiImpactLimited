import secrets
from uuid import uuid4

import pyotp
from pydantic import SecretStr

from app.db import settings
from app.modules import identity

from .test_outreach import BASE, account, payload

AUTH = BASE + "/auth/"


def test_google_review_and_activation(c, school, monkeypatch):
    profile = payload()
    cfg = settings()
    monkeypatch.setattr(cfg, "google_client_id", "client")
    monkeypatch.setattr(cfg, "sms_phone_key", SecretStr(secrets.token_hex(32)))
    claims = dict(sub=uuid4().hex, email=profile["email"], email_verified=True)

    def google(token, request, audience):
        assert audience == "client"
        return {**claims, "nonce": token}

    monkeypatch.setattr(identity, "verify_oauth2_token", google)

    def verify():
        key = c.post(AUTH + "challenge", json=dict(channel="google")).json()["challenge"]
        body = dict(challenge=key, credential=key)
        assert (
            c.post(AUTH + "verify", json={**body, "credential": "wrong-nonce"}).status_code == 401
        )
        r = c.post(AUTH + "verify", json=body)
        assert r.status_code == 200, r.text
        assert c.post(AUTH + "verify", json=body).status_code == 401
        return r.json()

    data = verify()
    assert data["step"] == "details" and data["email"] == profile["email"]
    ticket = data["ticket"]
    assert c.post(AUTH + "complete", json=dict(ticket=ticket, otp="000000")).status_code == 401
    arg = dict(ticket=ticket, profile=profile, school=False)
    assert c.post(AUTH + "apply", json={**arg, "profile": payload()}).status_code == 422
    application = c.post(AUTH + "apply", json=arg).json()["id"]
    assert c.post(AUTH + "apply", json=arg).status_code == 401
    assert verify()["step"] == "pending"
    ticket = c.post(
        BASE + "/admin/outreach/" + application + "/invite",
        headers=school["admin"],
        json=dict(username="u" + uuid4().hex, verified_adult_and_organization=True),
    ).json()["token"]
    assert verify()["step"] == "activate"
    secret = c.post(
        AUTH + "invitations/setup", json=dict(token=ticket, password=secrets.token_hex(20))
    ).json()["otp_secret"]
    otp = pyotp.TOTP(secret).now()
    assert c.post(AUTH + "invitations/confirm", json=dict(token=ticket, otp=otp)).is_success
    result = verify()
    assert result["step"] == "authenticator"
    body = dict(ticket=result["ticket"], otp=otp)
    assert c.post(AUTH + "complete", json=body).json()["workspace"] == "partner"
    assert c.post(AUTH + "complete", json=body).status_code == 401
    claims["sub"] = uuid4().hex
    assert verify()["step"] == "details"


def test_delivery_gate_and_codes(c, monkeypatch):
    cfg = settings()
    monkeypatch.setattr(cfg, "sms_phone_key", SecretStr(secrets.token_hex(32)))
    sent = []
    monkeypatch.setattr(identity, "deliver", lambda *args: sent.append(args))
    for channel, address in [("phone", "0712345678"), ("email", "sample@example.org")]:
        args = dict(channel=channel, address=address)
        assert c.post(AUTH + "challenge", json=args).status_code == 503
        for k, v in (
            dict(
                verification_sms=True,
                sms_mode="live",
                sms_live_approved=True,
                nextsms_api_token=SecretStr("test"),
                nextsms_sender="test",
            ).items()
            if channel == "phone"
            else dict(
                verification_email=True,
                email_mode="live",
                email_live_approved=True,
                smtp_host="test",
                smtp_username="test",
                smtp_password=SecretStr("test"),
                smtp_sender="test@example.org",
            ).items()
        ):
            monkeypatch.setattr(cfg, k, v)
        response = c.post(AUTH + "challenge", json=args)
        key = response.json()["challenge"]
        assert sent[-1][0] == channel
        assert (
            c.post(AUTH + "verify", json=dict(challenge=key, credential="abcdef")).status_code
            == 401
        )
        body = dict(challenge=key, credential=sent[-1][2])
        assert c.post(AUTH + "verify", json=body).json()["step"] == "details"
        assert c.post(AUTH + "verify", json=body).status_code == 401


def test_partner_notification_read_scope(c, school):
    a = account(c, school["admin"])
    b = account(c, school["admin"])
    url = BASE + "/partner/notifications"
    item = c.get(url, headers=a).json()[0]
    seen = dict(ids=[item["id"]], through=item["updated"])
    assert c.put(url + "/read", headers=b, json=seen).is_success
    assert c.get(url, headers=a).json()[0]["read_at"] is None
    assert c.put(url + "/read", headers=a, json=seen).is_success
    assert c.get(url, headers=a).json()[0]["read_at"]
