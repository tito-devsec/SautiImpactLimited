import secrets
from uuid import uuid4

import pyotp

from app.db import engine, one

from .test_events import assignment, event_payload

BASE = "/api/v1"


def payload():
    return dict(
        organization="Test institution",
        kind="ngo",
        interest="kits",
        region="Dar es Salaam",
        contact="Test adult",
        email=uuid4().hex + "@example.org",
        phone="+255710000000",
        consent=True,
        message="A school partnership",
    )


def account(c, a):
    body = payload()
    res = c.post(BASE + "/public/partner-applications", json=body)
    assert res.status_code == 201, res.text
    i = res.json()["id"]
    url = BASE + "/admin/outreach/" + i + "/invite"
    name = "org" + uuid4().hex
    issue = dict(username=name, verified_adult_and_organization=True)
    token = c.post(url, headers=a, json=issue).json()["token"]
    pw = secrets.token_urlsafe(22)
    setup = c.post(BASE + "/auth/invitations/setup", json=dict(token=token, password=pw)).json()
    otp = pyotp.TOTP(setup["otp_secret"])
    assert c.post(
        BASE + "/auth/invitations/confirm", json=dict(token=token, otp=otp.now())
    ).is_success
    assert c.post(url, headers=a, json=issue).status_code == 409
    auth = c.post(
        BASE + "/auth/workspace-login", json=dict(username=name, password=pw, otp=otp.now())
    )
    assert auth.json()["workspace"] == "partner"
    return {"Authorization": "Bearer " + auth.json()["access_token"]}


def test_outreach(c, staff, school):
    a = school["admin"]
    p = account(c, a)
    with engine().begin() as s:
        uid = one(s, "SELECT account FROM stakeholder WHERE account IS NOT NULL LIMIT 1")["account"]
    assert (
        c.put(
            BASE + "/admin/schools/" + school["id"] + "/welfare",
            headers=a,
            json=dict(staff_id=str(uid), welfare_officer_verified=True, safeguarding_trained=True),
        ).status_code
        == 403
    )
    q = account(c, a)
    url = BASE + "/partner"
    assert c.get(url + "/profile", headers=school["head"]).status_code == 403
    assert c.get(BASE + "/admin/outreach", headers=p).status_code == 403
    assert c.get(BASE + "/organizations", headers=p).json() == []
    assert c.get(
        BASE + "/schools/" + school["id"] + "/menstrual/requests", headers=p
    ).status_code in (403, 404)
    fields = c.get(url + "/profile", headers=p).json()
    assert (
        c.patch(url + "/profile", headers=p, json={**fields, "kind": "government"}).status_code
        == 422
    )
    assert (
        c.patch(url + "/profile", headers=p, json={**fields, "region": "Dodoma"}).json()["region"]
        == "Dodoma"
    )
    assert c.get(url + "/profile", headers=q).json()["region"] == "Dar es Salaam"
    res = c.post(url + "/requests", headers=p, json={"message": "Please contact us"})
    i = res.json()["id"]
    assert c.put(BASE + "/admin/outreach/" + i, headers=a, json={"status": "in_review"}).is_success
    assert c.get(url + "/requests", headers=p).json()[0]["status"] == "in_review"
    assert i not in c.get(url + "/requests", headers=q).text
    assert "Please contact us" in c.get(BASE + "/admin/outreach", headers=a).text
    with engine().begin() as s:
        assert b"Please contact us" not in bytes(
            one(s, "SELECT payload_cipher FROM public_request WHERE id=:i", i=i)["payload_cipher"]
        )
    assert (
        c.post(
            url + "/event-requests", headers=p, json=dict(action="host", message="Host a visit")
        ).status_code
        == 201
    )
    assert c.post(BASE + "/auth/logout", headers=p).is_success
    assert c.get(url + "/profile", headers=p).status_code == 401


def test_publication(c, staff, school):
    a = school["admin"]
    t = assignment(c, staff, school)
    admin = staff(True)["headers"]
    e = event_payload(school["id"])
    i = c.post(BASE + "/events", headers=a, json=e).json()["id"]
    path = BASE + "/admin/public-events/" + i
    copy = dict(
        title_en="Visit",
        title_sw="Ziara",
        description_en="Open to partners",
        description_sw="Kwa washirika",
    )
    data = dict(**copy, permission_and_privacy_checked=True, revision=1)
    assert c.put(path, headers=admin, json=data).status_code == 409
    assert c.post(BASE + "/events/" + i + "/approve", headers=t["headers"]).is_success
    assert c.put(path, headers=a, json=data).status_code == 403
    vid = c.put(path, headers=admin, json=data).json()["id"]
    uri = BASE + "/public/events/" + vid
    item = c.get(uri).json()
    assert item["features"] == e["features"] and "school" not in item and "location" not in item
    assert vid in c.get(BASE + "/public/events").text
    assert c.post(
        BASE + "/public/event-requests", json={**payload(), "action": "join", "visit": vid}
    ).is_success
    assert c.delete(path, headers=a).is_success
    assert c.get(uri).status_code == 404
    for cat, route in [("story", "stories"), ("resource", "resources"), ("update", "updates")]:
        draft = c.post(
            BASE + "/admin/articles",
            headers=a,
            json={**copy, "category": cat, "publication_consent_checked": True},
        ).json()["id"]
        publish = BASE + "/admin/articles/" + draft + "?publish=true"
        assert c.put(publish, headers=a).status_code == 409
        assert c.put(publish, headers=admin).is_success
        assert draft in c.get(BASE + "/public/" + route).text


def test_forms(c):
    obj = payload()
    for path in ["pilot-applications", "partnership-inquiries", "contact"]:
        body = (
            {**obj, "kind": "school"}
            if path != "contact"
            else {k: obj[k] for k in ("contact", "phone", "email", "message", "consent")}
        )
        url = BASE + "/public/" + path
        assert c.post(url, json={**body, "consent": False}).status_code == 422
        assert c.post(url, json=body).status_code == 201
