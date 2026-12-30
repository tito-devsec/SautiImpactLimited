from app.common import today


def test_withdrawal(c, staff):
    admin = staff(True)["headers"]
    path = "/api/v1/lessons"
    data = dict(
        title="Sample",
        body="Reviewed content",
        topic="hygiene",
        locale="en",
        audience="18-24",
        source="https://example.org",
        valid_until=str(today()),
    )
    i = c.post(path, headers=admin, json=data).json()["id"]
    assert i in {r["id"] for r in c.get(path + "/pending", headers=admin).json()}
    review = path + "/" + i + "/approval?approved="
    assert c.put(review + "true", headers=staff(True)["headers"]).is_success
    assert c.put(review + "false", headers=admin).is_success
    assert not c.get("/api/v1/packs/en?audience=18-24").json()
