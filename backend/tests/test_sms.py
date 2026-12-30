from datetime import timedelta
from uuid import uuid4

from app.common import today


def test_stop(c, staff):
    a, b = staff(True)["headers"], staff(True)["headers"]
    base = "/api/v1/sms/"
    data = dict(
        endpoint=str(uuid4()),
        proof=str(uuid4()),
        expiry=str(today() + timedelta(days=7)),
        topic="MTOTOHAKI",
    )
    sub = c.post(base + "subscriptions", headers=a, json=data).json()

    def cmd(command, headers=b):
        return c.post(
            base + "subscriptions/" + sub["id"] + "/commands",
            headers=headers,
            json={"command": command},
        )

    assert cmd("CONFIRM", a).status_code == 403
    assert cmd("CONFIRM").json()["state"] == "active"
    for n in [1, 0]:
        assert c.post(base + "simulate", headers=a).json()["simulated"] == n
    assert cmd("ACHA").json()["state"] == "revoked"
    assert cmd("STOP").json()["state"] == "revoked"
    assert cmd("CONFIRM").status_code == 409
