import base64
import io
import wave
from datetime import timedelta

from app.common import today

from .test_events import assignment, enroll

BASE = "/api/v1"


def test_early_years_and_guardian_voice(c, staff, org):
    school, foreign = org("head"), org("head")
    teacher, outsider = assignment(c, staff, school), assignment(c, staff, foreign)
    child, guardian = enroll(c, school, teacher, "6-9")
    older, student = enroll(c, school, teacher, "10-12")
    prefix = f"{BASE}/schools/{school['id']}/early-years"
    path = prefix + "/" + child["id"]
    assert c.get(path + "/needs", headers=outsider["headers"]).status_code == 403
    assert (
        c.get(prefix + "/" + older["id"] + "/needs", headers=teacher["headers"]).status_code == 404
    )
    data = {
        "hearing": "support_needed",
        "vision": "unknown",
        "mobility": "no_current_need",
        "learning": "unknown",
    }
    assert c.put(path + "/needs", headers=teacher["headers"], json=data).status_code == 200
    assert c.get(path + "/needs", headers=teacher["headers"]).json() == data
    assert (
        c.put(
            path + "/attendance",
            headers=teacher["headers"],
            json={"day": str(today()), "status": "absent"},
        ).status_code
        == 200
    )
    assert len(c.get(BASE + "/early-years/guardian/alerts", headers=guardian).json()) == 1
    assert c.get(BASE + "/early-years/guardian/alerts", headers=student).status_code == 403
    device = c.post(
        path + "/devices",
        headers=teacher["headers"],
        json={"device": "hearing", "problem": "broken"},
    )
    assert device.status_code == 201, device.text
    assert (
        c.put(
            path + "/devices/" + device.json()["id"] + "/resolve", headers=teacher["headers"]
        ).status_code
        == 200
    )
    assert c.get(path + "/devices", headers=teacher["headers"]).json()[0]["resolved"]
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\0" * 1600)
    audio = buf.getvalue()
    body = {
        "mime": "audio/wav",
        "payload": base64.b64encode(audio).decode(),
        "guardian_voice_only": True,
    }
    assert (
        c.post(BASE + "/early-years/guardian/voice", headers=student, json=body).status_code == 403
    )
    r = c.post(BASE + "/early-years/guardian/voice", headers=guardian, json=body)
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    assert c.get(prefix + "/voice", headers=outsider["headers"]).status_code == 403
    assert c.get(prefix + "/voice/" + mid + "/audio", headers=teacher["headers"]).content == audio
    assert c.get(BASE + "/early-years/guardian/voice", headers=guardian).json()[0]["read_at"]


def test_bilingual_age_library_review(c, staff, org):
    school = org("head")
    teacher = assignment(c, staff, school)
    _, guardian = enroll(c, school, teacher, "6-9")
    _, student = enroll(c, school, teacher, "10-12")
    author, reviewer = staff(True), staff(True)
    body = {
        "age_band": "6-9",
        "category": "education",
        "title_en": "Synthetic story",
        "title_sw": "Hadithi ya majaribio",
        "body_en": "Synthetic content only",
        "body_sw": "Maudhui ya majaribio tu",
        "source": "https://example.org/synthetic",
        "reference": "Synthetic educational fixture",
        "valid_until": str(today() + timedelta(days=5)),
    }
    r = c.post(BASE + "/admin/learning", headers=author["headers"], json=body)
    assert r.status_code == 201, r.text
    cid = r.json()["id"]
    assert c.get(BASE + "/learning", headers=guardian).json() == []
    assert (
        c.put(
            BASE + "/admin/learning/" + cid + "/approval?approved=true", headers=author["headers"]
        ).status_code
        == 409
    )
    assert (
        c.put(
            BASE + "/admin/learning/" + cid + "/approval?approved=true", headers=reviewer["headers"]
        ).status_code
        == 200
    )
    records = c.get(BASE + "/learning", headers=guardian).json()
    assert len(records) == 1 and records[0]["title_sw"] == "Hadithi ya majaribio"
    assert c.get(BASE + "/learning", headers=student).json() == []
    query = {"locale": "sw", "query": "Hadithi"}
    assert (
        c.post(BASE + "/learning/rights/search", headers=guardian, json=query).json()[0]["id"]
        == cid
    )
    assert c.post(BASE + "/learning/rights/search", headers=student, json=query).json() == []

    assert (
        c.get(
            f"{BASE}/schools/{school['id']}/learning?age_band=6-9", headers=teacher["headers"]
        ).json()[0]["id"]
        == cid
    )
    assert (
        c.put(
            BASE + "/admin/learning/" + cid + "/approval?approved=false",
            headers=reviewer["headers"],
        ).status_code
        == 200
    )
    assert c.get(BASE + "/learning", headers=guardian).json() == []
