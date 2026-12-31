from datetime import timedelta
from uuid import uuid4

from app.common import today
from app.db import engine, execute, one
from app.modules.auth import digest

from .test_events import assignment, enroll
from .test_outreach import account

BASE = "/api/v1"


def key(headers):
    return {**headers, "Idempotency-Key": str(uuid4())}


def partner_id(headers):
    with engine().begin() as s:
        return str(
            one(
                s,
                """SELECT p.id FROM stakeholder p JOIN staff_session t ON t.staff_id=p.account
            WHERE t.digest=:d""",
                d=digest(headers["Authorization"].split()[1]),
            )["id"]
        )


def test_verified_needs_and_portal(c, org, school, staff):
    other, ngo = org("head", "matron"), org("coordinator")
    admin = school["admin"]
    partner, outsider = account(c, admin), account(c, admin)
    community = c.post(
        BASE + "/admin/communities",
        headers=admin,
        json={"name": uuid4().hex, "district": "Ilala", "region": "Dar es Salaam"},
    ).json()["id"]
    assert c.put(
        BASE + f"/admin/schools/{school['id']}/community",
        headers=admin,
        json={"community_id": community, "verified": True},
    ).is_success
    assert c.get(school["url"] + "/community", headers=school["head"]).json()["id"] == community
    assert c.get(school["url"] + "/community", headers=other["head"]).status_code == 404
    link = BASE + f"/admin/stakeholders/{partner_id(partner)}/organization"
    mapping = {"organization_id": ngo["id"], "verified_same_organization": True}
    assert c.put(link, headers=partner, json=mapping).status_code == 403
    assert c.put(link, headers=admin, json=mapping).is_success
    body = {
        "kind": "interpreters",
        "topic": "access",
        "units": 4,
        "due": str(today()),
        "partners": [ngo["id"]],
        "community_id": community,
    }
    assert (
        c.post(other["url"] + "/needs", headers=key(other["matron"]), json=body).status_code == 422
    )
    r = c.post(school["url"] + "/needs", headers=key(school["matron"]), json=body)
    assert r.status_code == 201, r.text
    need = r.json()["id"]
    assert c.get(BASE + "/partner/opportunities", headers=partner).json() == []
    assert c.post(school["url"] + f"/needs/{need}/approve", headers=school["head"]).is_success
    assert c.get(BASE + "/partner/opportunities", headers=outsider).json() == []
    item = c.get(BASE + "/partner/opportunities", headers=partner).json()[0]
    assert item["kind"] == "interpreters" and item["remaining"] == 4 and item["community_name"]
    assert "learner_id" not in item
    path = BASE + f"/partner/opportunities/{need}/pledges"
    q = {"units": 3, "eta": str(today())}
    assert c.post(path, headers=key(outsider), json=q).status_code == 403
    headers = key(partner)
    p = c.post(path, headers=headers, json=q)
    assert p.status_code == 201, p.text
    assert c.post(path, headers=headers, json=q).json() == p.json()
    assert c.post(path, headers=key(partner), json=q).status_code == 409
    receipt = school["url"] + f"/pledges/{p.json()['id']}/resource-receipts"
    delivery = {"units": 3, "reference": str(uuid4())}
    assert c.post(receipt, headers=key(school["matron"]), json=delivery).status_code == 403
    assert c.post(receipt, headers=key(school["head"]), json=delivery).status_code == 201
    assert c.get(school["url"] + "/inventory/balance", headers=school["head"]).json()["stock"] == 0
    assert c.get(BASE + "/partner/opportunities", headers=partner).json()[0]["delivered"] == 3
    assert c.get(BASE + "/partner/commitments", headers=partner).json()[0]["received"] == 3
    assert c.delete(link, headers=admin).is_success
    assert c.get(BASE + "/partner/opportunities", headers=partner).json() == []
    assert c.post(path, headers=key(partner), json=q).status_code == 403


def test_reach_and_forecasting(c, org, staff):
    a = staff(True)["headers"]
    reviewer = staff(True)["headers"]
    assert c.get(BASE + "/public/reach").json()["status"] == "unpublished"
    schools = [org("head", "matron") for _ in range(3)]
    teacher = assignment(c, staff, schools[0])
    learner, _ = enroll(c, schools[0], teacher, "6-9")
    path = BASE + f"/schools/{schools[0]['id']}/learners/{learner['id']}/reach"
    body = {"program": "rights", "actual_support_confirmed": True}
    assert c.put(path, headers=schools[1]["head"], json=body).status_code == 403
    assert c.put(path, headers=teacher["headers"], json=body).is_success
    assert c.put(path, headers=teacher["headers"], json=body).is_success
    assert c.post(BASE + "/admin/reach/drafts", headers=a).status_code == 409
    # Synthetic verified school data. No real learners or identities.
    with engine().begin() as s:
        for school in schools:
            comm = one(
                s,
                "INSERT INTO community(name,district,region) VALUES(:n,'Ilala','Dar es Salaam') RETURNING id",
                n=uuid4().hex,
            )["id"]
            admin = one(s, "SELECT id FROM staff WHERE admin ORDER BY id LIMIT 1")["id"]
            execute(
                s, "INSERT INTO school_community VALUES(:o,:m,:u)", o=school["id"], m=comm, u=admin
            )
            for _ in range(10):
                lid = one(
                    s,
                    """INSERT INTO learner_profile(school,code,age_band,consent_basis,consent_until,created_by)
                  VALUES(:o,:code,'10-12','school',:d,:u) RETURNING id""",
                    o=school["id"],
                    code=uuid4().hex,
                    d=today() + timedelta(days=10),
                    u=admin,
                )["id"]
                for program in ("rights", "access"):
                    execute(
                        s,
                        "INSERT INTO reach_evidence(learner_id,program,confirmed_by) VALUES(:i,:p,:u)",
                        i=lid,
                        p=program,
                        u=admin,
                    )
    r = c.post(BASE + "/admin/reach/drafts", headers=a)
    assert r.status_code == 201, r.text
    publish = BASE + f"/admin/reach/drafts/{r.json()['id']}/publish"
    assert c.post(publish, headers=a).status_code == 409
    assert c.post(publish, headers=reviewer).is_success
    assert c.get(BASE + "/public/reach").json()["counts"] == {
        "children_reached_at_least": 30,
        "schools_reached": 3,
        "communities_reached": 3,
    }
    url = schools[0]["url"] + "/resource-demand/learning_kits"
    assert (
        c.get(url + "/evaluation", headers=schools[0]["head"]).json()["reason"] == "stale_history"
    )
    for day in range(60):
        r = c.put(
            url,
            headers=schools[0]["head"],
            json={"day": str(today() - timedelta(days=day)), "units": day % 7 + 5},
        )
        assert r.status_code == 200, r.text
    forecast = c.get(url + "/evaluation", headers=schools[0]["head"]).json()
    assert forecast["model"] == "ridge-lag-v1" and forecast["auto_promote"] is False
    assert c.get(url + "/evaluation", headers=schools[1]["head"]).status_code == 404


def test_voice_trends(c, school):
    path = school["url"] + "/voice/trends"
    assert c.get(path, headers=school["matron"]).status_code == 403
    r = c.get(path, headers=school["head"]).json()
    assert r["model"] == "aggregate-frequency" and r["unusual_week"] is None
