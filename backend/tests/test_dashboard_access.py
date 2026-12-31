import secrets
from uuid import uuid4

import pyotp

from .test_outreach import BASE, account, payload


def test_school_registration_activation_and_scope(c, school, org):
    other = org("head")
    admin = school["admin"]
    body = dict(payload(), kind="school")
    request = c.post(BASE + "/public/pilot-applications", json=body)
    assert request.status_code == 201, request.text
    review = BASE + "/admin/outreach/" + request.json()["id"]
    url = review + "/school-invite"
    staff = dict(
        username="school" + uuid4().hex,
        school_id=school["id"],
        role="teacher",
        verified_adult_and_school=True,
    )
    assert c.post(url, json=staff).status_code == 401
    assert c.post(url, json=staff, headers=school["head"]).status_code == 403
    assert c.post(url, json=dict(staff, role="admin"), headers=admin).status_code == 422
    assert (
        c.post(url, json=dict(staff, verified_adult_and_school=False), headers=admin).status_code
        == 422
    )
    assert (
        c.post(
            review + "/invite",
            json=dict(username=staff["username"], verified_adult_and_organization=True),
            headers=admin,
        ).status_code
        == 409
    )
    token = c.post(url, headers=admin, json=staff).json()["token"]
    new_token = c.post(url, headers=admin, json=staff).json()["token"]
    pw = secrets.token_urlsafe(20)
    setup_url = BASE + "/auth/invitations/setup"
    assert c.post(setup_url, json=dict(token=token, password=pw)).status_code == 404
    setup = c.post(setup_url, json=dict(token=new_token, password=pw)).json()
    otp = pyotp.TOTP(setup["otp_secret"])
    confirm = BASE + "/auth/invitations/confirm"
    assert c.put(school["url"] + "/verification?verified=false", headers=admin).is_success
    assert c.post(confirm, json=dict(token=new_token, otp=otp.now())).status_code == 409
    assert c.put(school["url"] + "/verification?verified=true", headers=admin).is_success
    assert c.post(confirm, json=dict(token=new_token, otp=otp.now())).is_success
    assert c.post(confirm, json=dict(token=new_token, otp=otp.now())).status_code == 404
    assert c.post(url, headers=admin, json=staff).status_code == 409
    login = c.post(
        BASE + "/auth/workspace-login",
        json=dict(username=staff["username"], password=pw, otp=otp.now()),
    )
    assert login.json()["workspace"] == "school"
    h = {"Authorization": "Bearer " + login.json()["access_token"]}
    roles = c.get(BASE + "/organizations", headers=h).json()
    assert len(roles) == 1 and roles[0]["id"] == school["id"] and roles[0]["role"] == "teacher"
    assert c.get(BASE + "/partner/profile", headers=h).status_code == 403
    assert c.get(other["url"] + "/needs", headers=h).status_code == 404
    assert c.get(school["url"] + "/needs", headers=h).is_success
    learners = BASE + "/schools/" + school["id"] + "/learners"
    assert c.get(learners, headers=h).status_code == 403
    assert c.get(learners, headers=account(c, admin)).status_code == 403
    assert c.post(BASE + "/auth/logout", headers=h).is_success
    assert c.get(school["url"] + "/needs", headers=h).status_code == 401
