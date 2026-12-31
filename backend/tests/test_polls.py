from datetime import timedelta

from app.common import today

from .test_events import assignment, enroll


def test_kura_yetu_school_scope_single_ballot_and_suppression(c, staff, org):
    a, b = org("head"), org("head")
    teacher, other = assignment(c, staff, a), assignment(c, staff, b)
    _, student = enroll(c, a, teacher, "10-12")
    _, guardian = enroll(c, a, teacher, "6-9")
    _, foreign = enroll(c, b, other, "13-19")
    root = a["url"] + "/polls"
    body = {"closes": str(today() + timedelta(days=2)), "options": ["access", "water"]}
    r = c.post(root, headers=teacher["headers"], json=body)
    assert r.status_code == 201, r.text
    p = r.json()["id"]
    ticket = f"/api/v1/voice/polls/{p}/ticket"
    assert c.get("/api/v1/voice/polls", headers=student).json() == []
    assert c.post(ticket, headers=student).status_code == 404
    assert c.post(root + f"/{p}/approve", headers=b["head"]).status_code == 404
    assert c.post(root + f"/{p}/approve", headers=a["head"]).is_success
    assert c.get("/api/v1/voice/polls", headers=foreign).json() == []
    assert c.get("/api/v1/voice/polls", headers=guardian).status_code == 403
    assert c.post(ticket, headers=foreign).status_code == 404
    assert c.post(ticket, headers=guardian).status_code == 403
    r = c.post(ticket, headers=student)
    assert r.status_code == 201, r.text
    ballot = {"token": r.json()["token"], "category": "access"}
    assert c.post(ticket, headers=student).status_code == 409
    assert c.post("/api/v1/voice/ballot", json={**ballot, "category": "privacy"}).status_code == 422
    assert c.post("/api/v1/voice/ballot", json=ballot).is_success
    assert c.post("/api/v1/voice/ballot", json=ballot).status_code == 404
    assert c.get(root + f"/{p}/results", headers=teacher["headers"]).status_code == 409
    assert c.post(root + f"/{p}/close", headers=a["head"]).is_success
    assert c.get(root + f"/{p}/results", headers=teacher["headers"]).json() == []
    assert c.get(root + f"/{p}/results", headers=other["headers"]).status_code == 404
