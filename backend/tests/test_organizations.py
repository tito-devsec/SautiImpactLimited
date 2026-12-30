def test_org(c, school, staff):
    url = "/api/v1/organizations"
    assert c.get(url, headers=school["head"]).json()[0]["id"] == school["id"]
    assert c.get(url, headers=staff()["headers"]).json() == []
    assert (
        c.put(
            url + "/" + school["id"] + "/verification?verified=false", headers=school["head"]
        ).status_code
        == 403
    )
