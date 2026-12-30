from uuid import uuid4

from app.common import today


def test_isolation_and_retry(c, school, org):
    path = school["url"] + "/inventory"
    headers = {**school["matron"], "Idempotency-Key": str(uuid4())}
    data = dict(kind="opening", day=str(today()), units=240)
    for _ in range(2):
        assert c.post(path + "/movements", headers=headers, json=data).json()["stock"] == 240
    data["kind"] = "issue"
    assert c.post(path + "/movements", headers=headers, json=data).status_code == 409
    headers["Idempotency-Key"] = str(uuid4())
    assert (
        c.post(path + "/movements", headers=headers, json={**data, "units": 241}).status_code == 409
    )
    assert c.get(path + "/balance", headers=org("head")["head"]).status_code == 404
    assert (
        c.post(path + "/movements", headers={**headers, **school["head"]}, json=data).status_code
        == 403
    )
    assert len(c.get(path + "/movements", headers=headers).json()) == 1
