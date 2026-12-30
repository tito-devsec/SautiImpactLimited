from uuid import uuid4

from app.common import today

from .test_events import assignment, enroll

BASE = "/api/v1"


def test_private_pad_support_and_atomic_stock(c, staff, org):
    school, other = org("head", "matron"), org("head")
    teacher = assignment(c, staff, school, "teacher")
    outsider = assignment(c, staff, other)
    young, _ = enroll(c, school, teacher, "6-9")
    _, student = enroll(c, school, teacher, "10-12")
    _, student2 = enroll(c, school, teacher, "13-19")
    _, guardian = enroll(c, school, teacher, "6-9")
    inv = school["url"] + "/inventory"
    assert (
        c.post(
            inv + "/movements",
            headers={**school["matron"], "Idempotency-Key": str(uuid4())},
            json={"day": str(today()), "kind": "opening", "units": 10},
        ).status_code
        == 201
    )
    mine = BASE + "/menstrual/my"
    endpoint = f"{BASE}/schools/{school['id']}/menstrual"
    assert c.post(mine, headers=guardian, json={"units": 3}).status_code == 403
    r = c.post(mine, headers=student, json={"units": 4})
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert c.post(mine, headers=student, json={"units": 1}).status_code == 409
    assert c.get(mine, headers=student2).json() == []
    assert c.post(mine + "/" + rid + "/cancel", headers=student2).status_code == 404
    assert c.get(endpoint + "/requests", headers=school["admin"]).status_code == 403
    assert c.get(endpoint + "/requests", headers=outsider["headers"]).status_code == 403
    assert c.get(endpoint + "/requests", headers=school["matron"]).status_code == 403
    assert c.get(endpoint + "/requests", headers=teacher["headers"]).json()[0]["id"] == rid
    assert (
        c.put(
            endpoint + "/requests/" + rid, headers=teacher["headers"], json={"status": "fulfilled"}
        ).status_code
        == 409
    )
    assert (
        c.put(
            endpoint + "/requests/" + rid, headers=teacher["headers"], json={"status": "approved"}
        ).status_code
        == 200
    )
    assert (
        c.put(
            endpoint + "/requests/" + rid, headers=teacher["headers"], json={"status": "fulfilled"}
        ).status_code
        == 200
    )
    assert (
        c.put(
            endpoint + "/requests/" + rid, headers=teacher["headers"], json={"status": "fulfilled"}
        ).status_code
        == 200
    )
    assert c.get(endpoint + "/stock", headers=teacher["headers"]).json()["stock"] == 6
    assert c.get(mine, headers=student).json()[0]["status"] == "fulfilled"
    young_req = c.post(
        endpoint + "/requests",
        headers=teacher["headers"],
        json={"learner_id": young["id"], "units": 7},
    )
    assert young_req.status_code == 201, young_req.text
    young_id = young_req.json()["id"]
    assert (
        c.put(
            endpoint + "/requests/" + young_id,
            headers=teacher["headers"],
            json={"status": "approved"},
        ).status_code
        == 200
    )
    assert (
        c.put(
            endpoint + "/requests/" + young_id,
            headers=teacher["headers"],
            json={"status": "fulfilled"},
        ).status_code
        == 409
    )
    assert c.get(endpoint + "/stock", headers=teacher["headers"]).json()["stock"] == 6
    month = today().replace(day=1)
    report = c.get(endpoint + "/monthly", headers=teacher["headers"], params={"month": str(month)})
    assert report.status_code == 200, report.text
    assert report.json()["requested_units"] == 11 and report.json()["fulfilled_units"] == 4
    assert young["code"] not in report.text
