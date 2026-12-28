"""Run against a local Uvicorn server."""

import os

from playwright.sync_api import sync_playwright

base = os.getenv("SMARTROBOR_URL", "http://127.0.0.1:8000")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    for width in [1440, 390]:
        page = browser.new_page(viewport={"width": width, "height": 890})
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "response",
            lambda r: errors.append(str(r.status) + r.url) if r.status >= 400 else None,
        )
        page.goto(base + "/ui", wait_until="networkidle")
        for key, selector in [
            ("directory", ".cards section"),
            ("registered", ".cards section"),
            ("nearby", ".cards section"),
            ("taxonomy", "tbody tr"),
            ("statistics", "canvas"),
            ("insights", ".output table"),
            ("matching", "input[type=password]"),
            ("coverage", "canvas"),
            ("evaluation", "tbody tr"),
            ("recommend", "#analysis"),
        ]:
            page.goto(base + "/ui#" + key)
            try:
                page.locator(selector).first.wait_for()
            except Exception:
                print(errors, page.locator("#view").inner_text()[:300])
                raise
            print(
                width,
                key,
                page.evaluate("document.documentElement.scrollWidth"),
                flush=True,
            )
            if key == "directory":
                page.fill("#directory [name=q]", "1000000083")
                with page.expect_response("**/search?*") as pending:
                    page.click("#directory form button.primary")
                pending.value.finished()
                page.wait_for_function(
                    'document.querySelectorAll(".cards section").length===1'
                )
                page.locator('[data-act="detail:M1000000083"]').wait_for()
                page.click("[data-act=map]")
                page.wait_for_selector("#pins")
                assert page.locator("#pins path.leaflet-interactive").count() == 25
                page.click("[data-act=cards]")
                page.click('[data-act="detail:M1000000083"]')
                try:
                    page.locator(".focus section").wait_for()
                except Exception:
                    print(errors, page.locator("#directory").inner_text()[:600])
                    raise
                assert not page.locator(".focus [data-act^=pin]").count()
            if key == "nearby":
                page.click("[data-act=map]")
                page.wait_for_selector("#pins")
                assert page.locator("#pins path.leaflet-interactive").count() > 25
            if key == "recommend":
                page.click("#analysis .run")
                page.wait_for_selector("[data-related]")
                page.locator("[data-related]").first.click()
                page.wait_for_selector("#directory .cards section")
                assert page.input_value("#directory [name=category]")
        assert not errors, errors
        page.close()
    browser.close()
