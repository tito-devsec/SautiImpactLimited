"""Run the production web build in Chromium against the disposable FastAPI test DB."""

import mimetypes
import os
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import pyotp
import pytest

from .test_events import assignment, enroll
from .test_outreach import BASE, payload

SITE = Path(__file__).resolve().parents[2] / "frontend/public/site"
URL = "https://sauti.test/#/"


@pytest.mark.skipif(
    not os.getenv("CHROMIUM_PATH"), reason="Requires Chromium and production web build"
)
def test_dashboard_routes(c, school, staff, org):
    from playwright.sync_api import expect, sync_playwright

    assert (SITE / "index.html").exists()
    teacher = assignment(c, staff, school)
    guardian, _ = enroll(c, school, teacher, "6-9")
    errors = []

    def dispatch(route):
        req = route.request
        url = urlsplit(req.url)
        if url.path.startswith(BASE + "/"):
            res = c.request(
                req.method,
                url.path + ("?" + url.query if url.query else ""),
                headers={
                    k: v
                    for k, v in req.headers.items()
                    if k in ("authorization", "content-type", "idempotency-key")
                },
                content=req.post_data_buffer,
            )
            if res.is_error and res.json().get("code") != "partner_required":
                errors.append((url.path, res.status_code, res.json().get("code")))
            route.fulfill(
                status=res.status_code,
                body=res.content,
                content_type=res.headers.get("content-type", "application/json"),
            )
        else:
            asset = (SITE / (url.path.lstrip("/") or "index.html")).resolve()
            if asset.is_relative_to(SITE) and asset.is_file():
                route.fulfill(
                    path=asset,
                    content_type=mimetypes.guess_type(asset)[0] or "application/octet-stream",
                )
            else:
                route.fulfill(status=404)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ["CHROMIUM_PATH"])
        page = browser.new_page(viewport={"width": 1280, "height": 850})
        page.set_default_timeout(4500)
        page.route("https://sauti.test/**", dispatch)
        page.on("pageerror", lambda e: errors.append(str(e)))

        def field(name):
            return page.locator(f"main form [name={name}]")

        def submit():
            page.locator('main form button[type="submit"]').click()

        def login(kind, account):
            page.goto(URL + "login?method=username")
            expect(page.locator(".entry-tools img")).to_be_visible()
            for key in ("username", "password"):
                field(key).fill(account[key])
            if "secret" in account:
                field("otp").fill(pyotp.TOTP(account["secret"]).now())
            else:
                expect(field("otp")).to_have_count(0)
            submit()
            expect(page.locator(".workspace-heading")).to_be_visible()
            expect(page).to_have_url(URL + kind)
            assert not errors, errors

        def sweep(kind):
            nav = page.locator(".workspace-nav a")
            paths = nav.evaluate_all("(items)=>items.map(x=>x.href)")
            assert len(paths) > 1
            for address in paths:
                page.goto(address)
                expect(page.locator(".workspace-nav a.active")).to_have_attribute(
                    "href", "#/" + address.split("#/")[1]
                )
                expect(page.locator(".workspace-page")).not_to_contain_text("Loading…")
                assert not errors, (address, errors)
                assert page.locator(".workspace-page").inner_text().strip()
                no_overflow()
            page.goto(URL + kind)

        def logout():
            page.locator(".signout").click()
            expect(page.locator(".workspace")).to_have_count(0)

        def no_overflow():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        for kind in ("school", "government"):
            page.goto(
                URL + "register?method=form&as=" + ("school" if kind == "school" else "partner")
            )
            expect(page.locator(".entry-tools img")).to_be_visible()
            for name, value in dict(payload(), kind=kind).items():
                if name == "kind" and kind == "school":
                    continue
                if name in ("kind", "interest"):
                    field(name).select_option(value)
                elif name == "consent":
                    field(name).check()
                else:
                    field(name).fill(value)
            submit()
            ref = page.locator("main .notice code").inner_text()
            assert not errors, errors
        username = "u" + uuid4().hex
        token = c.post(
            BASE + "/admin/outreach/" + ref + "/invite",
            headers=school["admin"],
            json=dict(username=username, verified_adult_and_organization=True),
        ).json()["token"]
        page.goto(URL + "login?activate=1")
        password = secrets.token_urlsafe(20)
        field("token").fill(token)
        field("password").fill(password)
        submit()
        key = page.locator("form code").inner_text()
        field("otp").fill(pyotp.TOTP(key).now())
        submit()
        expect(page).to_have_url(URL + "login?method=username")
        login("partner", dict(username=username, password=password, secret=key))
        expect(page.locator(".role-government")).to_be_visible()
        for width in (360, 1280):
            page.set_viewport_size({"width": width, "height": 850})
            intro = page.locator(".role-intro").bounding_box()
            heading = page.locator(".workspace-heading").bounding_box()
            assert intro["y"] >= heading["y"] + heading["height"]
            no_overflow()
        sweep("partner")
        page.locator('.workspace-nav a[href="#/partner/needs"]').click()
        page.goto(URL + "school/learners")
        expect(page).to_have_url(URL + "partner")
        no_overflow()
        logout()
        for role in ("matron", "head", "coordinator"):
            member = staff()
            target = org("coordinator") if role == "coordinator" else school
            assert c.put(
                target["url"] + "/members",
                headers=target["admin"],
                json={"staff_id": member["id"], "role": role},
            ).is_success
            route = "coordinator" if role == "coordinator" else "school"
            login(route, member)
            if role in ("matron", "coordinator"):
                expect(page.locator(".role-" + role)).to_be_visible()
            if role == "matron":
                expect(page.locator('.workspace-nav a[href="#/school/links"]')).to_have_count(0)
            sweep(route)
            expect(page.locator('.workspace-nav a[href="#/school/learners"]')).to_have_count(0)
            logout()
        officer = staff()
        assert c.put(
            BASE + "/admin/schools/" + school["id"] + "/welfare",
            headers=school["admin"],
            json=dict(
                staff_id=officer["id"], welfare_officer_verified=True, safeguarding_trained=True
            ),
        ).is_success
        login("school", officer)
        sweep("school")
        expect(page.locator('.workspace-nav a[href="#/school/learners"]')).to_have_count(0)
        logout()
        login("school", teacher)
        sweep("school")
        page.locator('.workspace-nav a[href="#/school/learners"]').click()
        field("until").fill((datetime.now(UTC).date() + timedelta(days=30)).isoformat())
        field("consent").check()
        page.locator(".workspace-page form .primary").click()
        expect(page.locator(".credential")).to_have_count(0)
        expect(page.locator(".learner").filter(has_text="10-12")).to_be_visible()
        page.locator(".workspace-toggle").click()
        expect(page.locator(".workspace-nav")).to_be_hidden()
        page.locator(".workspace-toggle").click()
        logout()
        page.set_viewport_size({"width": 360, "height": 760})
        login("guardian", guardian)
        no_overflow()
        page.locator(".workspace-toggle").click()
        expect(page.locator(".workspace-nav")).to_be_visible()
        expect(page.locator('.workspace-nav a[href="#/guardian/voice"]')).to_have_count(0)
        no_overflow()
        logout()
        page.goto(URL + "school/links")
        expect(page).to_have_url(URL + "login")
        assert not errors, errors
        browser.close()
