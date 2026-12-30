import pyotp


def test_login(c, staff):
    base = "/api/v1/auth/"
    operator = staff()
    body = {k: operator[k] for k in ("username", "password")}
    body["otp"] = pyotp.TOTP(operator["secret"]).now()
    assert c.get(base + "me").status_code == 401
    invalid = c.post(base + "login", json={**body, "name": "private"})
    assert invalid.status_code == 422 and body["password"] not in invalid.text
    r = c.post(base + "login", json=body)
    assert r.status_code == 200
    assert c.post(base + "login", json=body).status_code == 401
    h = {"Authorization": "Bearer " + r.json()["access_token"]}
    assert c.get(base + "me", headers=h).json()["id"] == operator["id"]
    assert c.post(base + "logout", headers=h).status_code == 200
    assert c.get(base + "me", headers=h).status_code == 401
