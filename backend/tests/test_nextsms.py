import json
from datetime import datetime, time, timedelta
from uuid import uuid4

import httpx
import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr

from app.common import today
from app.db import engine, execute, one, settings
from app.integrations.nextsms import BASE, SEND, TEST, NextSMS, ProviderFailure
from app.sms_worker import EAT, reconcile, reserve, run_cycle, send_reserved

URL = "/api/v1/messaging"
PID = "90071992547409931234"


def transport(path, calls):
    def handle(req):
        calls.append(req)
        assert req.url.host == "messaging-service.co.tz"
        assert req.headers["Authorization"] == "Bearer test-token"
        if req.method == "POST":
            assert req.url.path == path
            data = json.loads(req.content)
            assert set(data) == {"from", "to", "text", "reference"}
            assert data["from"] == "Sauti"
            assert data["to"].startswith("255")
            return httpx.Response(
                200,
                json={
                    "messages": [
                        {
                            "to": data["to"],
                            "messageId": int(PID),
                            "status": {"groupName": "PENDING", "name": "PENDING_WAITING_DELIVERY"},
                        }
                    ]
                },
            )
        assert req.url.path in {"/api/v2/reports", "/api/v2/logs"}
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "messageId": PID,
                        "reference": req.url.params.get("reference"),
                        "delivery": "DELIVERED",
                    }
                ]
            },
        )

    return httpx.MockTransport(handle)


def test_transport():
    calls = []
    p = NextSMS("test-token", "Sauti", transport(TEST, calls))
    try:
        assert p.send("255700000001", "Hello", str(uuid4()), "test").state == "tested"
        assert len(calls) == 1 and str(calls[0].url) == BASE + TEST
    finally:
        p.close()

    def fail(req):
        raise httpx.ReadTimeout("timeout", request=req)

    p = NextSMS("test-token", "Sauti", httpx.MockTransport(fail))
    with pytest.raises(ProviderFailure):
        p.send("255700000001", "Hello", str(uuid4()), "live")
    p.close()


@pytest.fixture
def messaging(c, staff, monkeypatch):
    cfg = settings()
    for key, value in {
        "sms_encryption_key": SecretStr(Fernet.generate_key().decode()),
        "sms_phone_key": SecretStr("test-phone-key-not-a-production-secret"),
        "nextsms_api_token": SecretStr("test-token"),
        "nextsms_callback_token": SecretStr("test-callback-token-separate-000000"),
        "sms_inbound_token": SecretStr("test-inbound-token-separate-000000"),
        "sms_stop_number": "0700000000",
        "nextsms_sender": "Sauti",
        "sms_mode": "live",
        "sms_live_approved": True,
        "sms_daily_limit": 100,
    }.items():
        monkeypatch.setattr(cfg, key, value)
    a, b = staff(True)["headers"], staff(True)["headers"]
    lesson = c.post(
        "/api/v1/lessons",
        headers=a,
        json=dict(
            title="Somo",
            body="Somo la majaribio tu",
            topic="hygiene",
            locale="sw",
            audience="10-13",
            source="https://example.org",
            section="test",
            valid_until=str(today() + timedelta(days=30)),
        ),
    )
    assert lesson.status_code == 201, lesson.text
    assert c.put(
        "/api/v1/lessons/" + lesson.json()["id"] + "/approval?approved=true", headers=b
    ).is_success
    t = c.post(
        URL + "/templates",
        headers=a,
        json={"lesson": lesson.json()["id"], "body": "Somo la majaribio tu."},
    )
    assert t.status_code == 201, t.text
    tpath = URL + "/templates/" + t.json()["id"] + "?approved=true"
    assert c.put(tpath, headers=a).status_code == 409
    assert c.put(tpath, headers=b).is_success

    def enroll(phone):
        body = dict(
            phone=phone,
            recipient="child_managed",
            audience="10-13",
            topics=["hygiene"],
            proof=str(uuid4()),
            consent_version="v1",
            expiry=str(today() + timedelta(days=30)),
            recipient_confirmed=True,
            safe_phone=True,
            guardian_verified=True,
            learner_assented=True,
        )
        assert (
            c.post(
                URL + "/contacts", headers=a, json={**body, "guardian_verified": False}
            ).status_code
            == 422
        )
        r = c.post(URL + "/contacts", headers=a, json=body)
        assert r.status_code == 201, r.text
        obj = r.json()
        assert "phone" not in obj
        path = URL + "/contacts/" + obj["id"] + "/review"
        decision = {"approved": True, "evidence_verified": True}
        assert c.post(path, headers=a, json=decision).status_code == 403
        assert c.post(path, headers=b, json=decision).json()["state"] == "active"
        return obj, body

    yield cfg, a, b, enroll
    with engine().begin() as s:
        execute(s, "UPDATE sms_contact SET state='revoked',phone_cipher=NULL")
        execute(s, "UPDATE sms_template SET active=false")


def test_consent_live_reports(c, messaging):
    cfg, a, b, enroll = messaging
    contact, body = enroll("0700000001")
    with engine().connect() as s:
        row = one(s, "SELECT phone_cipher,phone_key FROM sms_contact WHERE id=:i", i=contact["id"])
        assert b"255700000001" not in bytes(row["phone_cipher"])
        assert "700000001" not in row["phone_key"]
    calls = []
    provider = NextSMS("test-token", "Sauti", transport(SEND, calls))
    try:
        at = datetime.combine(today(), time(cfg.sms_hour), tzinfo=EAT)
        assert run_cycle(provider, cfg, at) == 1
        assert run_cycle(provider, cfg, at) == 0
        assert len(calls) == 1
        payload = {"token": "wrong", "messageId": PID, "status": "DELIVERED"}
        assert c.post(URL + "/nextsms/callback", json=payload).status_code == 401
        payload["token"] = cfg.nextsms_callback_token.get_secret_value()
        with engine().begin() as s:
            execute(
                s,
                "UPDATE sms_delivery SET updated=now()-interval '5 minutes' WHERE provider_id=:pid",
                pid=PID,
            )
        reconcile(provider)
        assert c.post(URL + "/nextsms/callback", json=payload).is_success
        assert c.post(URL + "/nextsms/callback", json={**payload, "status": "FAILED"}).is_success
        d = c.get(URL + "/deliveries", headers=a).json()[0]
        assert d["state"] == "delivered"
        assert "provider_id" not in d
        assert c.post(URL + "/withdraw", json={"code": contact["withdrawal_code"]}).is_success
        assert c.post(URL + "/withdraw", json={"code": contact["withdrawal_code"]}).is_success
        assert (
            c.post(URL + "/contacts", headers=a, json={**body, "proof": str(uuid4())}).status_code
            == 409
        )
    finally:
        provider.close()


def test_stop_between_reserve_and_send(c, messaging):
    cfg, a, b, enroll = messaging
    obj, body = enroll("0700000002")
    now = datetime.combine(today(), time(cfg.sms_hour), tzinfo=EAT)
    identifier = reserve(cfg, now)
    assert identifier
    assert (
        c.post(
            URL + "/inbound/opt-out", json={"phone": body["phone"], "keyword": "ACHA"}
        ).status_code
        == 401
    )
    assert c.post(
        URL + "/inbound/opt-out",
        headers={"X-Gateway-Token": cfg.sms_inbound_token.get_secret_value()},
        json={"phone": body["phone"], "keyword": "ACHA"},
    ).is_success
    calls = []
    p = NextSMS("test-token", "Sauti", transport(SEND, calls))
    try:
        assert not send_reserved(identifier, p, cfg, now)
        assert not calls
    finally:
        p.close()
    assert (
        c.put(
            URL + "/contacts/" + obj["id"] + "/renew",
            headers=a,
            json={**body, "proof": str(uuid4())},
        ).status_code
        == 409
    )


def test_guardian_join_and_sandbox(c, messaging, monkeypatch):
    cfg, a, b, _ = messaging
    response = c.post(URL + "/join-invitations", headers=a)
    assert response.status_code == 201, response.text
    token = response.json()["token"]
    body = dict(
        token=token,
        phone="0700000003",
        recipient="guardian_managed",
        audience="10-13",
        topics=["hygiene"],
        consent_version="v1",
        recipient_confirmed=True,
        safe_phone=True,
        guardian_declared=True,
        learner_assented=True,
    )
    response = c.post(URL + "/join", json=body)
    assert response.status_code == 201, response.text
    contact = response.json()
    assert contact["state"] == "pending"
    assert c.post(URL + "/join", json=body).status_code == 404
    monkeypatch.setattr(cfg, "sms_mode", "test")
    monkeypatch.setattr(cfg, "nextsms_test_recipient", "255700000099")
    calls = []
    provider = NextSMS("test-token", "Sauti", transport(TEST, calls))
    try:
        now = datetime.combine(today(), time(cfg.sms_hour), tzinfo=EAT)
        assert run_cycle(provider, cfg, now) == 0
        assert c.post(
            URL + "/contacts/" + contact["id"] + "/review",
            headers=b,
            json={"approved": True, "evidence_verified": True},
        ).is_success
        assert run_cycle(provider, cfg, now) == 1
        assert json.loads(calls[0].content)["to"] == "255700000099"
        assert c.get(URL + "/deliveries", headers=a).json()[0]["state"] == "tested"
    finally:
        provider.close()
