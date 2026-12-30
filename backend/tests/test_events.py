from datetime import UTC, datetime, timedelta

from app.db import engine, execute, one

BASE = "/api/v1"


def assignment(c, staff, school, role="teacher"):
    teacher = staff()
    assert (
        c.put(
            school["url"] + "/members",
            headers=school["admin"],
            json={"staff_id": teacher["id"], "role": role},
        ).status_code
        == 200
    )
    assert (
        c.put(
            f"{BASE}/admin/schools/{school['id']}/focal",
            headers=school["admin"],
            json={
                "staff_id": teacher["id"],
                "female_teacher_verified": True,
                "safeguarding_trained": True,
            },
        ).status_code
        == 200
    )
    return teacher


def enroll(c, school, teacher, band):
    payload = {
        "age_band": band,
        "consent_basis": "parent" if band == "6-9" else "school",
        "consent_confirmed": True,
        "consent_until": (datetime.now(UTC).date() + timedelta(days=60)).isoformat(),
    }
    res = c.post(
        f"{BASE}/schools/{school['id']}/learners", headers=teacher["headers"], json=payload
    )
    assert res.status_code == 201, res.text
    person = res.json()
    login = c.post(
        BASE + "/portal/login",
        json={"username": person["username"], "password": person["password"]},
    )
    assert login.status_code == 200, login.text
    return person, {"Authorization": "Bearer " + login.json()["access_token"]}


def event_payload(school, ngo=None, capacity=2):
    return {
        "school": school,
        "organizer": ngo,
        "title_en": "Accessible workshop",
        "title_sw": "Warsha jumuishi",
        "description_en": "Learning together",
        "description_sw": "Tujifunze pamoja",
        "starts_at": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
        "location": "School hall",
        "category": "training",
        "features": ["sign_language_interpreter", "wheelchair_accessible"],
        "capacity": capacity,
    }


def test_accessible_events_workflow(c, staff, org):
    a, b, ngo = org("head"), org("head"), org("coordinator")
    t, other = assignment(c, staff, a), assignment(c, staff, b)
    _, student = enroll(c, a, t, "10-12")
    _, second = enroll(c, a, t, "13-19")
    _, parent = enroll(c, a, t, "6-9")
    _, outsider = enroll(c, b, other, "13-19")
    path = BASE + "/events"
    body = event_payload(a["id"], ngo["id"], 1)
    assert c.post(path, headers=ngo["coordinator"], json=body).status_code == 403
    assert (
        c.put(
            f"{BASE}/admin/schools/{a['id']}/event-partners",
            headers=a["admin"],
            json={"ngo_id": ngo["id"], "authorized": True},
        ).status_code
        == 200
    )
    event = c.post(path, headers=ngo["coordinator"], json=body)
    assert event.status_code == 201, event.text
    assert c.get(path + "/notifications", headers=t["headers"]).json()[0]["kind"] == "event_pending"
    eid = event.json()["id"]
    ep = path + "/" + eid
    assert c.get(ep, headers=student).status_code == 404
    assert c.get(path, headers=student).json() == []
    assert c.get(path, headers=parent).status_code == 403
    assert c.post(ep + "/approve", headers=other["headers"]).status_code == 404
    assert c.post(ep + "/approve", headers=a["admin"]).status_code == 403
    assert c.post(ep + "/approve", headers=t["headers"]).status_code == 200
    assert len(c.get(path, headers=student).json()) == 1
    assert c.get(ep, headers=outsider).status_code == 404
    assert (
        c.get(path + "/notifications", headers=parent).json()[0]["title_sw"]
        == "Tukio jipya shuleni"
    )
    assert c.put(ep + "/rsvp", headers=parent, json={"support": []}).status_code == 403
    r = c.put(ep + "/rsvp", headers=student, json={"support": ["menstrual_kit", "interpreter"]})
    assert r.status_code == 200, r.text
    rid = r.json()["id"]
    assert (
        c.put(ep + "/rsvp", headers=student, json={"support": ["interpreter"]}).json()["id"] == rid
    )
    assert c.put(ep + "/rsvp", headers=second, json={"support": []}).status_code == 409
    mine = c.get(path + "/my", headers=student)
    assert mine.status_code == 200, mine.text
    assert mine.json()[0]["support"] == ["interpreter"]
    assert c.get(path + "/my", headers=second).json() == []
    assert c.get(ep + "/roster", headers=student).status_code == 401
    assert c.get(ep + "/roster", headers=ngo["coordinator"]).status_code == 403
    assert c.get(ep + "/roster", headers=a["admin"]).status_code == 403
    assert c.get(ep + "/roster", headers=other["headers"]).status_code == 404
    roster = c.get(ep + "/roster", headers=t["headers"])
    assert roster.status_code == 200, roster.text
    assert roster.json()[0]["support"] == ["interpreter"]
    export = c.get(ep + "/attendance.csv", headers=t["headers"])
    assert export.status_code == 200 and "interpreter" not in export.text
    assert (
        c.put(
            ep + "/roster/" + rid + "/attendance",
            headers=t["headers"],
            json={"attendance": "present"},
        ).status_code
        == 409
    )
    # Edits invalidate prior approval. Only reapproved content is shown to learners.
    edit = {k: v for k, v in body.items() if k not in ("school", "organizer")}
    edit["title_en"] = "Updated workshop"
    assert c.put(ep, headers=ngo["coordinator"], json=edit).status_code == 200
    assert c.get(ep, headers=student).status_code == 404
    assert c.get(path + "/my", headers=student).json() == []
    assert c.post(ep + "/approve", headers=t["headers"]).status_code == 200
    with engine().begin() as conn:
        execute(
            conn,
            "UPDATE accessible_event SET starts_at=now()-interval '1 minute' WHERE id=:i",
            i=eid,
        )
        assert (
            one(conn, "SELECT support_cipher FROM event_rsvp WHERE id=:i", i=rid)["support_cipher"]
            != b'["interpreter"]'
        )
    assert (
        c.put(
            ep + "/roster/" + rid + "/attendance",
            headers=t["headers"],
            json={"attendance": "present"},
        ).status_code
        == 200
    )


def test_consent_revocation_and_staff_separation(c, staff, org):
    school = org("head")
    t = assignment(c, staff, school, "matron")
    learner, student = enroll(c, school, t, "10-12")
    url = f"{BASE}/schools/{school['id']}/learners/{learner['id']}"
    assert c.get(BASE + "/auth/me", headers=student).status_code == 401
    assert (
        c.put(
            url + "/consent", headers=school["head"], json={"consent_confirmed": False}
        ).status_code
        == 403
    )
    assert (
        c.put(url + "/consent", headers=t["headers"], json={"consent_confirmed": False}).status_code
        == 200
    )
    assert c.get(BASE + "/portal/me", headers=student).status_code == 401
    assert (
        c.post(
            BASE + "/portal/login",
            json={"username": learner["username"], "password": learner["password"]},
        ).status_code
        == 401
    )
