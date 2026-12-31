from datetime import timedelta

from app.common import today
from app.db import engine, one

from .test_events import assignment, enroll

BASE = "/api/v1/participation/"


def test_accountless_forms(c, staff, org):
    school = org("head")
    teacher = assignment(c, staff, school)
    matron = assignment(c, staff, school, "matron")
    root = school["url"]
    auth = matron["headers"]

    def issue(learner, activity="feedback", headers=auth, poll=None):
        return c.post(
            root + "/participation-links",
            headers=headers,
            json=dict(learner_id=learner, activity=activity, poll_id=poll),
        )

    person = c.post(
        root + "/participants",
        headers=auth,
        json=dict(
            age_band="10-12",
            consent_basis="school",
            consent_until=str(today() + timedelta(days=7)),
            consent_confirmed=True,
        ),
    )
    assert person.status_code == 201, person.text
    learner = person.json()["id"]
    with engine().begin() as s:
        assert not one(s, "SELECT 1 FROM portal_account WHERE learner_id=:i", i=learner)
    assert issue(learner, headers=school["head"]).status_code == 403
    other = org("head")
    outsider = assignment(c, staff, other, "matron")
    assert issue(learner, headers=outsider["headers"]).status_code == 404
    young, _ = enroll(c, school, matron, "6-9")
    assert issue(young["id"]).status_code == 403

    def pass_for(activity="feedback", poll=None):
        r = issue(learner, activity, poll=poll)
        assert r.status_code == 201, r.text
        return {"token": r.json()["token"]}

    old = pass_for()
    key = pass_for()
    assert c.post(BASE + "inspect", json=old).status_code == 404
    view = c.post(BASE + "inspect", json=key).json()
    assert set(view) == {"activity", "options"} and view["activity"] == "feedback"
    assert c.post(BASE + "submit", json={**key, "units": 2}).status_code == 422
    for status in [200, 404]:
        r = c.post(BASE + "submit", json={**key, "category": "water"})
        assert r.status_code == status, r.text
    ticket = pass_for("pads")
    assert c.post(BASE + "submit", json={**ticket, "units": 2}).is_success
    poll = c.post(
        root + "/polls",
        headers=teacher["headers"],
        json=dict(closes=str(today()), options=["water", "access"]),
    ).json()["id"]
    assert issue(learner, "vote", poll=poll).status_code == 409
    assert c.post(root + f"/polls/{poll}/approve", headers=school["head"]).is_success
    assert c.get(root + "/participation-polls", headers=auth).json()[0]["id"] == poll
    ballot = pass_for("vote", poll)
    assert c.post(BASE + "submit", json={**ballot, "category": "supplies"}).status_code == 422
    assert c.post(BASE + "submit", json={**ballot, "category": "access"}).is_success
    assert issue(learner, "vote", poll=poll).status_code == 409
    key = pass_for()
    assert c.put(
        f"/api/v1/schools/{school['id']}/learners/{learner}/consent",
        headers=auth,
        json={"consent_confirmed": False},
    ).is_success
    assert c.post(BASE + "inspect", json=key).status_code == 404


def test_guardian_only_workspace(c, staff, school):
    teacher = assignment(c, staff, school)
    for age in ["6-9", "13-19"]:
        row, _ = enroll(c, school, teacher, age)
        response = c.post(
            "/api/v1/auth/workspace-login", json={k: row[k] for k in ("username", "password")}
        )
        if age == "6-9":
            assert response.json()["workspace"] == "guardian"
        else:
            assert response.status_code == 401
