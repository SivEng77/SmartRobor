"""Optional live Chrome integration checks. Requires Playwright and an existing local server."""

from playwright.sync_api import sync_playwright
import tempfile
from pathlib import Path
import json

base = "http://127.0.0.1:8000"
with sync_playwright() as engine:
    browser = engine.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 940})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "console",
        lambda m: (
            errors.append(m.text)
            if m.type == "error" and "422" not in m.text and "401" not in m.text
            else None
        ),
    )
    page.set_default_timeout(10000)
    page.goto(base + "/ui", wait_until="networkidle")

    def snap(name):
        page.screenshot(
            path=str(Path(tempfile.gettempdir()) / ("smartrobor-" + name + ".png"))
        )

    def click(action):
        page.locator(f'[data-do="{action}"]').click()

    def nav(key):
        if page.viewport_size["width"] <= 1050:
            page.locator("header [data-do=menu]").click()
        page.locator(f'nav a[href="#{key}"]').click()
        page.locator(f'nav a.active[href="#{key}"]').wait_for(state="attached")

    def run(key, sel=".run", code=200):
        if key in ("recommend","compare-businesses") and not page.url.endswith("#api"):
            page.select_option("#engine","v3")
        v3 = key == "location-intelligence" or (
            key in ["recommend", "compare-businesses"] and not page.url.endswith("#api")
        )
        url = "/api/" + (
            key if key.startswith("v3/") else ("v3/" if v3 else "v2/") + key
        )
        with page.expect_response(base + url) as r:
            page.locator(sel).click()
        assert r.value.status == code, (key, r.value.text())
        page.locator(".busy").wait_for(state="detached")
        return r.value.json()

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
            page.url
        )

    assert page.locator(".metric").count() == 4
    assert page.locator(".country path").count() == 25
    click("zoom-in")
    click("zoom-out")
    for i, b in enumerate([2000, 5000, 10000, 30000, 100000]):
        page.select_option("#preset", str(i))
        click("find")
        assert int(page.input_value("[name=investment_budget]")) == b
        d = run("recommend")
        print(b, d["total_recommendations"], flush=True)
        assert page.locator(".result-card").count() == d["total_recommendations"]
        if i == 0:
            assert page.locator(".notice").count()
        if i == 1:
            click("detail-0")
            assert page.locator("dialog progress").count() > 0
            click("close")
            click("finance-0")
            click("close")
            with page.expect_download() as file:
                click("save-0")
            assert json.loads(file.value.path().read_text(encoding="utf8"))["rank"] == 1
            click("compare-0")
            run("compare-businesses")
        nav("home")
    click("pick-5")
    page.fill('[data-custom="0"]', "6800")
    click("find")
    assert page.input_value("[name=investment_budget]") == "6800"
    click("inspect")
    click("close")
    click("reset")
    click("sample")
    page.fill("[name=emergency_reserve]", "7000")
    page.click(".run")
    assert page.inner_text("#formError")
    page.fill("[name=emergency_reserve]", "500")
    page.select_option("[name=province]", "Siem Reap")
    assert run("recommend")["province"] == "Siem Reap"
    page.select_option("[name=province]", "Phnom Penh")
    page.select_option("#language", "km")
    assert "អនុសាសន៍" in page.inner_text("h1")
    run("recommend")
    assert "នៅសល់" in page.inner_text("#results")
    page.select_option("#language", "en")
    for k in [
        "financial-analysis",
        "location-analysis",
        "competition-analysis",
        "compare-businesses",
        "risk-assessment",
        "business-cluster",
    ]:
        nav(k)
        d = run(k)
        assert page.inner_text("#results")
        fits()
        if k == "financial-analysis":
            assert "$3,780" in page.inner_text(
                "#results"
            ) and "$500" in page.inner_text("#results")
            assert page.locator("canvas").count() == 4
            assert page.evaluate(
                "Array.from(document.querySelectorAll('canvas')).every(c=>c.width && Chart.getChart(c))"
            )
            snap("finance")
        if k == "business-cluster":
            assert str(d["cluster"]) in page.inner_text("#results")
    nav("datasets")
    page.locator("table").wait_for()
    assert "Economic census" in page.inner_text("main")
    fits()
    nav("location-intelligence")
    assert run("location-intelligence")["direct_demand"] is None
    page.locator("#results table").wait_for()
    fits()
    nav("model-info")
    assert "XGBoost" in page.inner_text("main")
    assert (
        run("profitability-prediction", "[data-do=predict]")["status"] == "unavailable"
    )
    nav("api")
    for k in page.locator("#endpoint option").evaluate_all(
        "options=>options.map(o=>o.value)"
    ):
        page.select_option("#endpoint", k)
        click("example")
        d = run(k)
        assert json.loads(page.inner_text("#response pre")) == d
        print(k, "OK", flush=True)
    page.fill("#body", "{")
    click("send")
    assert "JSON" in page.inner_text("#alert")
    nav("history")
    assert page.locator(".record").count() >= 12
    assert not page.evaluate("localStorage.getItem('smartrobor.history.v1')")
    click("remove-0")
    click("replay-0")
    page.wait_for_selector("#response pre")
    nav("history")
    page.check("#persist")
    page.reload(wait_until="networkidle")
    assert page.locator(".record").count()
    page.uncheck("#persist")
    click("clearHistory")
    assert not page.locator(".record").count()
    for width in [820, 390]:
        page.set_viewport_size({"width": width, "height": 844})
        nav("home")
        fits()
        page.wait_for_timeout(250)
        snap(str(width))
        page.select_option("#language", "km")
        for k in [
            "recommend",
            "financial-analysis",
            "compare-businesses",
            "api",
            "datasets",
            "location-intelligence",
            "model-info",
            "home",
        ]:
            nav(k)
            fits()
            if k == "recommend":
                run(k)
                fits()
                snap("km" + str(width))
        page.select_option("#language", "en")
    print("Console and page errors", errors)
    assert not errors
    browser.close()
