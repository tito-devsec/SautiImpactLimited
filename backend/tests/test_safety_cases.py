from app.db import engine, one

from .test_events import assignment, enroll

BASE = "/api/v1"


def test_private_safeguarding_cases(c, staff, org):
    a, b = org("head"), org("head")
    t, other = assignment(c, staff, a), assignment(c, staff, b)
    officer = staff()
    _, student = enroll(c, a, t, "13-19")
    _, peer = enroll(c, a, t, "10-12")
    _, foreign = enroll(c, b, other, "13-19")
    young, guardian = enroll(c, a, t, "6-9")
    path = BASE + "/safety"
    url = f"{BASE}/schools/{a['id']}/safety/cases"
    body = {
        "category": "bullying",
        "urgent": True,
        "details": "Synthetic confidential detail",
        "anonymous": True,
    }
    assert c.post(path + "/report", headers=guardian, json=body).status_code == 403
    r = c.post(path + "/report", headers=student, json=body)
    assert r.status_code == 201, r.text
    case = r.json()
    assert case["welfare_routing_pending"]
    assert c.get(path + "/my", headers=student).json() == []
    assert c.get(path + "/my", headers=peer).json() == []
    assert (
        c.post(path + "/receipt", headers=foreign, json={"receipt": case["receipt"]}).status_code
        == 404
    )
    assert (
        c.post(path + "/receipt", headers=student, json={"receipt": case["receipt"]}).status_code
        == 200
    )
    with engine().begin() as conn:
        db = one(
            conn,
            "SELECT learner_id,detail_cipher,receipt_digest FROM safeguarding_case WHERE id=:i",
            i=case["id"],
        )
        assert (
            db["learner_id"] is None and b"Synthetic confidential detail" not in db["detail_cipher"]
        )
        assert db["receipt_digest"] != case["receipt"]
    assert c.get(url, headers=a["admin"]).status_code == 403
    assert c.get(url, headers=other["headers"]).status_code == 403
    assert c.get(url + "/" + case["id"], headers=officer["headers"]).status_code == 403
    assert (
        c.put(
            f"{BASE}/admin/schools/{a['id']}/welfare",
            headers=a["admin"],
            json={
                "staff_id": officer["id"],
                "welfare_officer_verified": True,
                "safeguarding_trained": True,
            },
        ).status_code
        == 200
    )
    view = c.get(url + "/" + case["id"], headers=officer["headers"])
    assert view.status_code == 200, view.text
    assert (
        view.json()["anonymous"]
        and view.json()["learner_code"] is None
        and view.json()["details"] == body["details"]
    )
    assert not view.json()["welfare_routing_pending"]
    case_url = url + "/" + case["id"] + "/status"
    assert c.put(case_url, headers=t["headers"], json={"status": "acknowledged"}).status_code == 200
    assert c.put(case_url, headers=t["headers"], json={"status": "in_review"}).status_code == 200
    assert c.put(case_url, headers=t["headers"], json={"status": "resolved"}).status_code == 403
    assert (
        c.put(case_url, headers=officer["headers"], json={"status": "resolved"}).status_code == 200
    )
    logs = c.get(url + "/" + case["id"] + "/audit", headers=officer["headers"])
    assert logs.status_code == 200 and len(logs.json()) == 4
    assert (
        c.post(path + "/receipt", headers=student, json={"receipt": case["receipt"]}).json()[
            "status"
        ]
        == "resolved"
    )
    named = c.post(path + "/report", headers=student, json={**body, "anonymous": False})
    assert named.status_code == 201, named.text
    assert len(c.get(path + "/my", headers=student).json()) == 1
    assert (
        c.post(
            path + "/receipt", headers=peer, json={"receipt": named.json()["receipt"]}
        ).status_code
        == 404
    )
    r = c.post(
        url,
        headers=t["headers"],
        json={
            "learner_id": young["id"],
            "category": "other",
            "urgent": False,
            "disclosed_in_person": True,
        },
    )
    assert r.status_code == 201, r.text
    assert (
        c.get(url + "/" + r.json()["id"], headers=officer["headers"]).json()["learner_code"]
        == young["code"]
    )
