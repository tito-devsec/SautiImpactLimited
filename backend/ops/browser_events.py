"""Optional real-browser smoke test. Run only on a fresh, disposable *_test database.

Build the frontend, install Playwright, and run from backend with PYTHONPATH=.
Set CHROMIUM_EXECUTABLE if using a system browser instead of Playwright Chromium.
"""

import os
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from cryptography.fernet import Fernet

os.environ["ENCRYPTION_KEY"] = Fernet.generate_key().decode()
import pyotp
import uvicorn
from fastapi.staticfiles import StaticFiles
from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

from app.db import engine, one
from app.main import app
from app.modules.auth import cipher, issue, passwords

assert engine().url.database and engine().url.database.endswith("_test"), (
    "Fresh disposable test DB required"
)


def create_staff(admin=False):
    n = "u" + uuid4().hex
    password = uuid4().hex
    secret = pyotp.random_base32()
    with engine().begin() as conn:
        ident = one(
            conn,
            "INSERT INTO staff(username,password_hash,otp_secret,admin) VALUES(:n,:p,:o,:a) RETURNING id",
            n=n,
            p=passwords.hash(password),
            o=cipher().encrypt(secret.encode()),
            a=admin,
        )["id"]
        token = issue(conn, ident).access_token
    return dict(
        id=str(ident),
        username=n,
        password=password,
        secret=secret,
        headers={"Authorization": "Bearer " + token},
    )


c = TestClient(app)
admin = create_staff(True)
teacher = create_staff()
school = c.post(
    "/api/v1/organizations",
    headers=admin["headers"],
    json={
        "name": "Browser synthetic " + uuid4().hex,
        "kind": "school",
        "district": "Ilala",
        "mode": "mixed",
    },
).json()["id"]
assert (
    c.put(
        f"/api/v1/organizations/{school}/verification?verified=true", headers=admin["headers"]
    ).status_code
    == 200
)
assert (
    c.put(
        f"/api/v1/organizations/{school}/members",
        headers=admin["headers"],
        json={"staff_id": teacher["id"], "role": "teacher"},
    ).status_code
    == 200
)
r = c.put(
    f"/api/v1/admin/schools/{school}/focal",
    headers=admin["headers"],
    json={"staff_id": teacher["id"], "female_teacher_verified": True, "safeguarding_trained": True},
)
assert r.status_code == 200, (r.status_code, r.text)


def enroll(band):
    r = c.post(
        f"/api/v1/schools/{school}/learners",
        headers=teacher["headers"],
        json={
            "age_band": band,
            "consent_basis": "parent" if band == "6-9" else "school",
            "consent_confirmed": True,
            "consent_until": (datetime.now(UTC).date() + timedelta(days=60)).isoformat(),
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


student = enroll("10-12")
guardian = enroll("6-9")
root = Path(__file__).resolve().parents[2] / "frontend" / "public"
app.mount("/events", StaticFiles(directory=root / "events", html=True), name="event_ui")
app.mount("/brand", StaticFiles(directory=root / "brand"), name="brand")
server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8765, log_level="warning"))
th = threading.Thread(target=server.run, daemon=True)
th.start()
while not server.started:
    time.sleep(0.1)
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM_EXECUTABLE"),
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )

    def login(person, adult):
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto("http://127.0.0.1:8765/events/")
        page.get_by_role("button", name="Tumia Kiingereza").click()
        if adult:
            page.get_by_role("button", name="School / NGO / admin").click()
        page.get_by_label("Username", exact=True).fill(person["username"])
        page.get_by_label("Password", exact=True).fill(person["password"])
        if adult:
            page.get_by_label("Authentication code").fill(pyotp.TOTP(person["secret"]).now())
        page.get_by_role("button", name="Sign in", exact=True).click()
        return page

    ap = login(admin, True)
    ap.get_by_role("button", name="+ Create event").click()
    # Choose synthetic school by ID-linked visible name, not hardcoded option order.
    school_name = next(
        o["name"]
        for o in c.get("/api/v1/organizations", headers=admin["headers"]).json()
        if o["id"] == school
    )
    ap.get_by_label("School / organizer").select_option(label=school_name + " · Sauti Impact")
    ap.get_by_label("Title (English)").fill("Browser event test")
    ap.get_by_label("Title (Swahili)").fill("Tukio la majaribio")
    ap.get_by_label("Description (English)").fill("Synthetic learning activity")
    ap.get_by_label("Description (Swahili)").fill("Shughuli ya majaribio")
    ap.get_by_label("Date and time (Tanzania time)").fill(
        (datetime.now(UTC) + timedelta(days=2, hours=3)).strftime("%Y-%m-%dT%H:%M")
    )
    ap.get_by_label("Location", exact=True).fill("School hall")
    ap.get_by_label("Sign language interpreter", exact=True).check()
    ap.get_by_role("button", name="Save for approval").click()
    expect(ap.get_by_text("Browser event test", exact=True)).to_be_visible(timeout=15000)
    tp = login(teacher, True)
    tp.get_by_role("button", name="View event").click()
    tp.get_by_role("button", name="Approve event").click()
    expect(tp.get_by_role("button", name="Approve event")).to_have_count(0, timeout=10000)
    sp = login(student, False)
    sp.get_by_role("button", name="View event").click()
    sp.get_by_label("Interpreter", exact=True).check()
    sp.get_by_label("Menstrual kit", exact=True).check()
    sp.get_by_role("button", name="Confirm attendance").click()
    expect(sp.get_by_role("button", name="Update RSVP")).to_be_visible(timeout=10000)
    sp.get_by_role("button", name="My events").click()
    expect(sp.get_by_text("Browser event test", exact=True)).to_be_visible()
    sp.get_by_role("button", name="Large text").click()
    sp.get_by_role("button", name="High contrast").click()
    assert sp.evaluate("document.documentElement.scrollWidth <= innerWidth")
    sp.get_by_role("button", name="Use Swahili").click()
    expect(sp.get_by_text("Tukio la majaribio", exact=True)).to_be_visible()
    gp = login(guardian, False)
    expect(gp.get_by_text("New school event", exact=True)).to_be_visible()
    expect(gp.get_by_role("button", name="My events")).to_have_count(0)
    tp.get_by_role("button", name="Events", exact=True).click()
    tp.get_by_role("button", name="View event").click()
    expect(tp.get_by_text("Interpreter · Menstrual kit", exact=True)).to_be_visible(timeout=10000)
    with tp.expect_download() as dl:
        tp.get_by_role("button", name="Export attendance CSV").click()
    assert "attendance-" in dl.value.suggested_filename
    assert "Menstrual kit" not in Path(dl.value.path()).read_text()
    browser.close()
server.should_exit = True
print(
    "Browser smoke: admin create, teacher approve, student RSVP/my, guardian notifications, teacher roster/CSV, SW and mobile contrast passed."
)
