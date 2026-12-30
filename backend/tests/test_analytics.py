from app.planning import safe_rate


def test_impact(c, school):
    r = c.get("/api/v1/public/impact").json()
    assert (
        set(r) == {"approved_cards", "as_of", "outcomes", "outcome_status"}
        and r["outcomes"] is None
    )
    url = school["url"] + "/impact/school"
    assert c.get(url).status_code == 401
    assert c.get(url, headers=school["head"]).json()["open_days"] == 0
    assert safe_rate(20, 40, 40, 1) is None and safe_rate(10, 11, 11, 4) is None
