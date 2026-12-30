from app.common import today


def test_human_review(c, staff):
    a, b = staff(True)["headers"], staff(True)["headers"]
    path = "/api/v1/lessons"
    data = dict(
        title="Haki ya mfano",
        body="Somo la majaribio",
        topic="rights",
        locale="sw",
        audience="14-17",
        source="https://example.org",
        valid_until=str(today()),
    )
    assert c.post(path, json=data, headers=a).status_code == 422
    card = c.post(path, json={**data, "section": "test"}, headers=a).json()
    review = path + "/" + card["id"] + "/approval?approved=true"
    assert c.put(review, headers=a).status_code == 409
    assert c.put(review, headers=b).is_success
    assert c.get("/api/v1/packs/sw?audience=14-17").json()
    assert not c.post("/api/v1/rights/search", json={"query": "mfano", "audience": "18-24"}).json()
    assert c.post("/api/v1/rights/search", json={"query": "mfano", "audience": "14-17"}).json()
