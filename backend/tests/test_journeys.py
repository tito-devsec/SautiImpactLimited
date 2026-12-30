from uuid import uuid4

from app.common import today


def test_visit(c, org):
    school = org("head", "matron", "safeguarding")
    ngo = org("coordinator")
    org_url = school["url"]
    assert ngo["id"] in {
        x["id"] for x in c.get(org_url + "/partners", headers=school["matron"]).json()
    }
    needs = org_url + "/needs"
    req = c.post(
        needs,
        headers={**school["matron"], "Idempotency-Key": str(uuid4())},
        json={
            "kind": "workshop",
            "topic": "hygiene",
            "units": 1,
            "due": str(today()),
            "partners": [ngo["id"]],
        },
    )
    assert req.status_code == 201
    i = req.json()["id"]
    assert c.get(needs, headers=school["head"]).json()[0]["approved"] is False
    assert c.post(needs + "/" + i + "/approve", headers=school["head"]).is_success
    pledge = c.post(
        ngo["url"] + "/opportunities/" + i + "/pledges",
        headers={**ngo["coordinator"], "Idempotency-Key": str(uuid4())},
        json={"units": 1, "eta": str(today())},
    ).json()["id"]
    for actor, path, role in [(school, "/pledges", "head"), (ngo, "/commitments", "coordinator")]:
        assert c.get(actor["url"] + path, headers=actor[role]).json()[0]["id"] == pledge
    assert (
        c.post(org_url + "/visits/" + pledge + "/complete", headers=school["head"]).status_code
        == 409
    )
    assert c.put(
        org_url + "/visits/" + pledge + "/clearance",
        headers=school["safeguarding"],
        json=dict(
            visitors_verified=True,
            staff_supervision=True,
            accessible_materials=True,
            no_child_identifiers=True,
        ),
    ).is_success
    assert c.post(org_url + "/visits/" + pledge + "/complete", headers=school["head"]).is_success
    assert c.get(ngo["url"] + "/impact/partner", headers=ngo["coordinator"]).json() == {
        "completed_visits": 1,
        "confirmed_pads": 0,
    }
    assert c.get(org_url + "/inventory/balance", headers=school["head"]).json()["stock"] == 0


def test_access_removed(c, school):
    path = school["url"]
    uid = c.get("/api/v1/auth/me", headers=school["matron"]).json()["id"]
    assert c.delete(path + "/members/" + uid, headers=school["admin"]).is_success
    assert c.get(path + "/inventory/balance", headers=school["matron"]).status_code == 404


def test_unauthenticated(c):
    import re

    from app.main import app

    for path, methods in app.openapi()["paths"].items():
        for method, op in methods.items():
            if op.get("security"):
                url = re.sub(r"\{[^}]+\}", lambda _: str(uuid4()), path)
                response = c.request(method, url)
                assert response.status_code == 401, (method, path, response.status_code)
