def test_anonymous_receipt(c, school):
    path = school["url"]
    headers = school["head"]
    ticket = c.post(path + "/passes", headers=headers).json()
    data = {**ticket, "category": "water"}
    assert c.post("/api/v1/voice", json={**data, "name": "demo"}).status_code == 422
    receipt = c.post("/api/v1/voice", json=data).json()
    assert c.post("/api/v1/voice", json=data).status_code == 404
    items = c.get(path + "/voice", headers=headers).json()
    assert "receipt" not in items[0]
    update = dict(stage="planned", action="repair")
    assert c.put(path + "/voice/" + items[0]["id"], headers=headers, json=update).is_success
    assert c.post("/api/v1/voice/status", json=receipt).json() == update
