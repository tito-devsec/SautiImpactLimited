"""Run from backend against a built public site and a migrated, disposable database."""

import os
import threading
import time
from pathlib import Path

import uvicorn
from cryptography.fernet import Fernet
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import expect, sync_playwright
from pydantic import SecretStr

from app.db import engine, settings
from app.main import app

if not (engine().url.database or "").endswith("_test"):
    raise SystemExit("Use a disposable database ending in _test")
settings().encryption_key = SecretStr(Fernet.generate_key().decode())
app.mount("/", StaticFiles(directory=Path("../frontend/public/site"), html=True))
port = 8186
server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
threading.Thread(target=server.run, daemon=True).start()
for _ in range(100):
    if server.started:
        break
    time.sleep(0.05)
assert server.started
base = f"http://127.0.0.1:{port}/#/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    desktop = browser.new_page(viewport={"width": 1440, "height": 900})
    desktop.goto(base)
    expect(desktop.locator(".partner-showcase")).to_contain_text("Our trusted partners")
    expect(desktop.locator(".partner-showcase")).to_contain_text("Illustrative partner slots")
    expect(desktop.locator(".partner-set")).to_have_count(2)
    desktop.set_viewport_size({"width": 2560, "height": 1080})
    assert (
        desktop.locator(".partner-set").first.bounding_box()["width"] + 1
        >= desktop.locator(".partner-marquee").bounding_box()["width"]
    )
    desktop.set_viewport_size({"width": 1440, "height": 900})
    desktop.locator(".partner-motion").click()
    expect(desktop.locator(".partner-marquee")).to_have_attribute("data-paused", "true")
    desktop.locator(".partner-motion").click()
    expect(desktop.locator(".partner-marquee")).to_have_attribute("data-paused", "false")
    expect(desktop.locator(".hero button")).to_have_count(0)
    assert (
        desktop.locator(".hero").evaluate("(el) => getComputedStyle(el, '::before').content")
        == "none"
    )
    expect(desktop.locator(".hero .second")).to_be_attached()
    desktop.get_by_role("button", name="Accessibility").click()
    pause = desktop.get_by_role("button", name="Pause hero photos")
    pause.click()
    expect(pause).to_have_attribute("aria-pressed", "true")
    expect(desktop.locator(".hero .second")).to_have_count(0)
    desktop.reload()
    expect(desktop.locator(".hero .second")).to_have_count(0)
    desktop.get_by_role("button", name="Accessibility").click()
    pause.click()
    expect(pause).to_have_attribute("aria-pressed", "false")
    expect(desktop.locator(".hero .second")).to_be_attached()
    desktop.keyboard.press("Escape")
    desktop.get_by_role("button", name="Programs", exact=True).hover()
    panel = desktop.locator("#menu-programs")
    expect(panel).to_be_visible()
    assert panel.bounding_box()["width"] > 1440 * 0.95
    desktop.get_by_role("link", name="Support by age").click()
    expect(desktop.locator("#ages")).to_be_in_viewport()
    desktop.get_by_role("button", name="About", exact=True).hover()
    expect(desktop.locator("#menu-about")).to_be_visible()
    assert desktop.locator("#menu-about").bounding_box()["width"] > 1440 * 0.95
    desktop.locator("#menu-about").get_by_text("Our values").click()
    expect(desktop.locator("#values")).to_be_in_viewport()
    desktop.get_by_role("button", name="About", exact=True).hover()
    desktop.get_by_role("link", name="About the founder").click()
    expect(desktop.locator("#founder")).to_be_in_viewport()
    expect(desktop.locator("#founder")).to_contain_text("Tito Oscar Mwaisengela")
    form = desktop.locator("footer form")
    form.locator("[name=contact]").fill("Test adult")
    form.locator("[name=email]").fill("adult@example.org")
    form.locator("[name=phone]").fill("+255710000000")
    form.locator("textarea").fill("Question about the proposed pilot")
    form.get_by_role("checkbox").check()
    with desktop.expect_response("**/api/v1/public/contact") as result:
        form.locator("[type=submit]").click()
    assert result.value.status == 201
    expect(desktop.locator("footer .notice code")).to_have_text(result.value.json()["id"])
    desktop.locator("footer").get_by_role("link", name="Privacy Policy", exact=True).last.click()
    expect(desktop.locator("main h1")).to_have_text("Privacy Policy")
    desktop.locator(".policyNav").get_by_role(
        "link", name="Photography, permission and generated illustrations"
    ).click()
    expect(desktop.locator("#images")).to_be_in_viewport()
    expect(desktop.locator("#images")).to_contain_text("AI-generated illustrations")
    desktop.locator("footer").get_by_role("link", name="Terms of Use", exact=True).click()
    expect(desktop.locator("main h1")).to_have_text("Terms of Use")
    expect(desktop.locator("#media")).to_contain_text("Apache License 2.0")
    desktop.goto(base + "register")
    expect(desktop.locator("main form").get_by_role("link", name="Privacy Policy")).to_be_visible()
    expect(desktop.locator("main form").get_by_role("link", name="Terms of Use")).to_be_visible()
    for width in [320, 390, 600, 768, 1080]:
        page = browser.new_page(
            viewport={"width": width, "height": 844},
            is_mobile=True,
            has_touch=True,
            reduced_motion="reduce",
        )
        page.set_default_timeout(4000)
        page.goto(base)
        expect(page.locator(".hero button")).to_have_count(0)
        expect(page.locator(".hero .second")).to_have_count(0)
        page.locator("button.hamb").tap()
        nav = page.locator("header nav")
        expect(nav).to_be_visible()
        expect(nav).to_contain_text("Programs")
        box = nav.bounding_box()
        assert abs(box["x"]) <= 1 and abs(box["width"] - width) <= 1, (width, box)
        for item in nav.locator(":scope > a, :scope > .menu > button").all():
            if item.is_visible():
                bounds = item.bounding_box()
                assert bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= width, (
                    width,
                    item.inner_text(),
                    bounds,
                )
                assert bounds["height"] >= 44
        nav.get_by_text("Programs", exact=True).tap()
        page.locator("#menu-programs").get_by_text("Sauti Access").tap()
        expect(page.locator("main h1")).to_have_text("Sauti Access")
        expect(page.locator("header nav")).to_be_hidden()
        page.locator(".tools > button").first.tap()
        page.locator(".prefs > button").tap()
        for btn in page.locator(".access button").all():
            btn.tap()
        page.keyboard.press("Escape")
        page.locator("button.hamb").tap()
        nav.get_by_role("button", name="Kuhusu", exact=True).tap()
        nav.get_by_role("link", name="Kuhusu mwanzilishi").tap()
        expect(page.locator("#founder")).to_be_in_viewport()
        expect(page.locator("#founder")).to_contain_text("Tito Oscar Mwaisengela")
        expect(nav).to_be_hidden()
        for route in [
            "",
            "about",
            "schools",
            "partners",
            "privacy",
            "privacy-policy",
            "terms-of-use",
            "events",
            "stories",
            "programs",
            "contact",
            "register",
            "login",
        ]:
            page.goto(base + route)
            expect(page.locator("main h1")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (route, width)
        page.close()
    browser.close()
server.should_exit = True
print(
    "Navigation, contact receipt, mobile, Swahili, contrast, text scaling and motion checks passed"
)
