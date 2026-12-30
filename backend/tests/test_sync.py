from datetime import datetime, timezone
from uuid import uuid4


def test_sync(c, school):
    headers = school["head"]
    actor = c.get("/api/v1/auth/me", headers=headers).json()["id"]
    url = school["url"] + "/sync"
    cmd = {
        "key": str(uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "assessment": dict(
            batch=str(uuid4()),
            phase="baseline",
            topic="access",
            attempted=40,
            correct=20,
            skipped=2,
        ),
    }
    body = dict(actor=actor, organization=school["id"], commands=[cmd])
    for _ in range(2):
        assert c.post(url, json=body, headers=headers).json()["acknowledged"] == [cmd["key"]]
    cmd["assessment"]["correct"] = 24
    assert c.post(url, json=body, headers=headers).json()["conflicts"] == [cmd["key"]]
    cmd["created_at"] = "2000-01-01T00:00:00Z"
    assert c.post(url, json=body, headers=headers).json()["expired"] == [cmd["key"]]
    body["actor"] = str(uuid4())
    assert c.post(url, json=body, headers=headers).status_code == 403
