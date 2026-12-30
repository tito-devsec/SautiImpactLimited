from uuid import uuid4

from app.common import today


def test_school_and_ngo(c, school, org):
    ngo = org("coordinator")

    def post(o, role, path, data):
        return c.post(
            o["url"] + path, json=data, headers={**o[role], "Idempotency-Key": str(uuid4())}
        )

    def available():
        return c.get(ngo["url"] + "/opportunities", headers=ngo["coordinator"]).json()

    n = post(
        school,
        "matron",
        "/needs",
        dict(kind="pads", units=320, topic="supplies", due=str(today()), partners=[ngo["id"]]),
    ).json()["id"]
    assert not available()
    assert post(school, "head", "/needs/" + n + "/approve", {}).is_success
    assert available()[0]["remaining"] == 320 and "school" not in available()[0]
    path = "/opportunities/" + n + "/pledges"
    p = post(ngo, "coordinator", path, dict(units=120, eta=str(today()))).json()["id"]
    assert post(ngo, "coordinator", path, dict(units=201, eta=str(today()))).status_code == 409
    delivery = dict(units=60, reference=str(uuid4()))
    for status in [201, 409]:
        assert post(school, "matron", "/pledges/" + p + "/receipts", delivery).status_code == status
    assert available()[0]["remaining"] == 200
    assert c.get(school["url"] + "/inventory/balance", headers=school["head"]).json()["stock"] == 60
