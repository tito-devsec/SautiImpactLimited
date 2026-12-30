from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from app.common import today


def test_competing_pledges(c, school, org):
    partners = [org("coordinator"), org("coordinator")]
    data = dict(
        kind="pads",
        units=100,
        topic="supplies",
        due=str(today()),
        partners=[p["id"] for p in partners],
    )
    n = c.post(
        school["url"] + "/needs",
        headers={**school["matron"], "Idempotency-Key": str(uuid4())},
        json=data,
    ).json()["id"]
    assert c.post(school["url"] + "/needs/" + n + "/approve", headers=school["head"]).is_success

    def offer(ngo):
        path = ngo["url"] + "/opportunities/" + n + "/pledges"
        return c.post(
            path,
            headers={**ngo["coordinator"], "Idempotency-Key": str(uuid4())},
            json={"units": 100, "eta": str(today())},
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(offer, partners)) == [201, 409]
