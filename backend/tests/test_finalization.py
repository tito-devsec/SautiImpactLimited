import base64
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr

from app.common import today
from app.db import engine, execute, one, settings
from app.limits import consume
from app.model_eval import evaluate
from app.scheduler import claim, deliver, generate


def test_notification_scheduler(c, school, org, staff, monkeypatch):
    ngo = org("coordinator")
    outsider = org("coordinator")
    u = school["url"]
    need = c.post(
        u + "/needs",
        headers={**school["matron"], "Idempotency-Key": str(uuid4())},
        json={
            "kind": "pads",
            "topic": "supplies",
            "units": 50,
            "due": str(today() + timedelta(days=2)),
            "partners": [ngo["id"]],
        },
    )
    assert need.status_code == 201, need.text
    nid = need.json()["id"]
    assert c.post(u + "/needs/" + nid + "/approve", headers=school["head"]).is_success
    generate()
    generate()
    inbox = c.get(ngo["url"] + "/notifications", headers=ngo["coordinator"]).json()
    relevant = [n for n in inbox if n["object_id"] == nid]
    assert len(relevant) == 1
    notice = relevant[0]["id"]
    assert not c.get(outsider["url"] + "/notifications", headers=outsider["coordinator"]).json()
    assert (
        c.put(
            outsider["url"] + "/notifications/" + notice + "/acknowledge",
            headers=outsider["coordinator"],
        ).status_code
        == 404
    )
    assert c.put(
        ngo["url"] + "/notifications/" + notice + "/acknowledge", headers=ngo["coordinator"]
    ).is_success
    mail = ngo["url"] + "/notification-email"
    assert (
        c.put(mail, headers=ngo["coordinator"], json={"email": "ops@example.test"}).json()[
            "enabled"
        ]
        is False
    )
    review = "/api/v1/admin/organizations/" + ngo["id"] + "/notification-email"
    assert (
        c.put(review, headers=ngo["admin"], json={"email": "wrong@example.test"}).status_code == 409
    )
    assert (
        c.put(review, headers=ngo["admin"], json={"email": "ops@example.test"}).json()["enabled"]
        is True
    )
    cfg = settings()
    monkeypatch.setattr(cfg, "email_mode", "test")
    identifier = claim(cfg)
    assert identifier
    assert deliver(identifier, cfg, lambda *_: pytest.fail("test must not send")) == "tested"
    assert c.delete(mail, headers=ngo["coordinator"]).is_success
    assert c.get(mail, headers=ngo["coordinator"]).json()["enabled"] is False
    assert c.get("/api/v1/admin/operations", headers=ngo["admin"]).is_success


def test_media_reviews_and_range(c, staff):
    a, b = staff(True)["headers"], staff(True)["headers"]
    path = "/api/v1/admin/media"
    data = b"WEBVTT\n\n00:00.000 --> 00:01.000\nMfano wa maandishi.\n"
    body = {
        "mime": "text/vtt",
        "source": "synthetic fixture",
        "license": "CC0-1.0",
        "no_child_identifiers": True,
        "payload": base64.b64encode(data).decode(),
    }
    assert c.post(path, json=body).status_code == 401
    assert (
        c.post(
            path,
            headers=a,
            json={**body, "payload": base64.b64encode(b"<script>bad</script>").decode()},
        ).status_code
        == 422
    )
    r = c.post(path, headers=a, json=body)
    assert r.status_code == 201, r.text
    asset = r.json()
    assert asset["sha256"] == hashlib.sha256(data).hexdigest()
    assert c.get(asset["path"]).status_code == 404
    assert c.get(path + "/" + asset["id"] + "/preview", headers=b).content == data
    review = path + "/" + asset["id"]
    approve = {
        "approved": True,
        "safeguarding_reviewed": True,
        "rights_verified": True,
        "format_verified": True,
    }
    assert c.put(review, headers=a, json=approve).status_code == 409
    assert c.put(review, headers=b, json=approve).is_success
    lesson = dict(
        title="Mfano",
        body="Maandishi ya majaribio",
        topic="hygiene",
        locale="sw",
        audience="14-17",
        source="https://example.test",
        valid_until=str(today()),
        media=[{k: asset[k] for k in ("format", "path", "sha256", "size")}],
    )
    r = c.post("/api/v1/lessons", headers=a, json=lesson)
    assert r.status_code == 201, r.text
    assert c.get(asset["path"]).status_code == 404
    assert c.put(
        "/api/v1/lessons/" + r.json()["id"] + "/approval?approved=true", headers=b
    ).is_success
    response = c.get(asset["path"], headers={"Range": "bytes=0-5"})
    assert response.status_code == 206 and response.content == data[:6]
    assert c.get(asset["path"], headers={"Range": "bytes=999999-"}).status_code == 416
    assert c.put(review, headers=b, json={"approved": False}).is_success
    assert c.get(asset["path"]).status_code == 404
    assert all(
        not x["media"] for x in c.get("/api/v1/packs/sw?audience=14-17&topic=hygiene").json()
    )


def test_shared_limit_race(monkeypatch):
    cfg = settings()
    monkeypatch.setattr(cfg, "rate_limit_key", SecretStr("r" * 48))
    monkeypatch.setattr(cfg, "rate_limit_per_minute", 5)
    peer = str(uuid4())
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda _: consume(peer, "/test"), range(20)))
    assert sum(results) == 5


def test_key_rotation(staff, monkeypatch):
    from app.crypto import staff_cipher
    from app.rotate_keys import rewrap

    cfg = settings()
    user = staff()
    old = cfg.encryption_key
    new = SecretStr(Fernet.generate_key().decode())
    monkeypatch.setattr(cfg, "encryption_key", new)
    monkeypatch.setattr(cfg, "previous_encryption_keys", old)
    assert rewrap()["staff"] > 0
    assert rewrap(verify_only=True)["staff"] == 0
    with engine().connect() as s:
        row = one(s, "SELECT otp_secret FROM staff WHERE id=:i", i=user["id"])
        assert staff_cipher().decrypt(bytes(row["otp_secret"])).decode() == user["secret"]
    monkeypatch.setattr(cfg, "encryption_key", old)
    monkeypatch.setattr(cfg, "previous_encryption_keys", new)
    rewrap()
    assert rewrap(verify_only=True)["staff"] == 0


def test_forecast_evaluation(c, school):
    result = evaluate([20 + (x % 7) * 4 for x in range(84)], 7)
    assert result["holdout"] == 14 and len(result["projection"]) == 7 and not result["auto_promote"]
    assert (
        c.get(school["url"] + "/inventory/forecast/evaluation", headers=school["head"]).json()[
            "state"
        ]
        == "review"
    )
    with engine().begin() as s:
        for n in range(56):
            execute(
                s,
                "INSERT INTO day_close(org,day,open,unmet) VALUES(:o,:d,true,:v)",
                o=school["id"],
                d=today() - timedelta(days=n),
                v=20 + (n % 7),
            )
    r = c.get(school["url"] + "/inventory/forecast/evaluation", headers=school["head"])
    assert r.is_success, r.text
    assert r.json()["observations"] == 56 and not r.json()["auto_promote"]


def test_reply_security(c, monkeypatch):
    cfg = settings()
    monkeypatch.setattr(cfg, "sms_inbound_token", SecretStr("test-token-long-separate-gateway-key"))
    monkeypatch.setattr(
        cfg, "sms_phone_key", SecretStr("test-phone-key-long-separate-from-gateway")
    )
    url = "/api/v1/messaging/inbound/reply"
    body = {"phone": "0700000998", "keyword": "STOP"}
    assert c.post(url, json=body).status_code == 401
    hdr = {"X-Gateway-Token": cfg.sms_inbound_token.get_secret_value()}
    assert c.post(url, headers=hdr, json={**body, "keyword": "START"}).status_code == 422
    assert c.post(url, headers=hdr, json=body).json()["action"] == "stop"
    assert c.post(url, headers=hdr, json={**body, "keyword": "MSAADA"}).json()["action"] == "help"


def test_model_snapshot_integrity(tmp_path):
    from app.retrieval import snapshot_digest

    (tmp_path / "model.safetensors").write_bytes(b"synthetic bytes")
    before = snapshot_digest(tmp_path)
    (tmp_path / "config.json").write_text("{}")
    assert snapshot_digest(tmp_path) != before
    (tmp_path / "unsafe.pkl").write_bytes(b"not a model")
    with pytest.raises(ValueError):
        snapshot_digest(tmp_path)


def test_email_uncertain_and_disabled_before_send(c, org, monkeypatch):
    import smtplib

    ngo = org("coordinator")
    path = ngo["url"] + "/notification-email"
    assert c.put(
        path, headers=ngo["coordinator"], json={"email": "delivery@example.test"}
    ).is_success
    assert c.put(
        "/api/v1/admin/organizations/" + ngo["id"] + "/notification-email",
        headers=ngo["admin"],
        json={"email": "delivery@example.test"},
    ).is_success
    with engine().begin() as s:
        ids = [
            one(
                s,
                "INSERT INTO notification(org,kind,object_id,event_key) VALUES(:o,'need_approved',:r,'test') RETURNING id",
                o=ngo["id"],
                r=uuid4(),
            )["id"]
            for _ in range(2)
        ]
    cfg = settings()
    monkeypatch.setattr(cfg, "email_mode", "live")
    first = claim(cfg)
    assert first in ids

    def uncertain(_cfg, address, _id):
        assert address == "delivery@example.test"
        raise smtplib.SMTPServerDisconnected("synthetic ambiguous delivery")

    assert deliver(first, cfg, uncertain) == "unknown"
    second = claim(cfg)
    assert second in ids and second != first
    assert c.delete(path, headers=ngo["coordinator"]).is_success
    assert (
        deliver(second, cfg, lambda *_: pytest.fail("disabled address must not send")) == "skipped"
    )
    assert claim(cfg) is None
