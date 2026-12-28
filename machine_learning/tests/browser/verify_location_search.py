"""Exercise the geographic dashboard in Chrome against the running local service."""

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
API = BASE + "/api/v2/"

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    context = browser.new_context(
        geolocation={"latitude": 12.4558, "longitude": 107.1881},
        permissions=["geolocation"],
    )
    page = context.new_page()
    page.set_default_timeout(9000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(BASE + "/ui#recommend", wait_until="networkidle")
    catalog = page.request.get(API + "locations/provinces").json()["provinces"]
    assert len(catalog) == 25

    def value(key):
        return page.input_value(f"[name={key}]")

    def choose(province):
        page.select_option("[name=province]", province)

    def click(action):
        page.click(f"[data-site={action}]")

    def ready():
        page.wait_for_selector("#site[data-ready=true]")
        page.locator("#site-status").filter(has_text="recorded places").wait_for()

    def analyze(route):
        if route in ("recommend","compare-businesses"):
            page.select_option("#engine","v3")
        with page.expect_response(
            (BASE + "/api/v3/" if route in ["recommend", "compare-businesses"] else API)
            + route
        ) as call:
            page.click("#analysis .run")
        assert call.value.status == 200, call.value.text()
        page.wait_for_selector("#results section")
        return call.value.request.post_data_json, call.value.json()

    page.select_option("[name=radius_m]", "5000")
    for row in catalog:
        name = row["name_en"]
        choose(name)
        lat, lon = row["reference_latitude"], row["reference_longitude"]
        assert float(value("latitude")) == lat and float(value("longitude")) == lon
        if name != "Phnom Penh":
            assert lat != 11.5564 and lon != 104.9282
        assert value("radius_m") == "5000"
        assert not page.inner_text("#results") and not page.inner_text("#alert")
        assert page.is_disabled("[name=district]") and page.is_disabled(
            "[name=commune]"
        )
        body, d = analyze("recommend")
        assert (
            body["latitude"],
            body["longitude"],
            body["province"],
            body["radius_m"],
        ) == (lat, lon, name, 5000)
        assert not {"district", "commune"}.intersection(body)
        assert d["province"] == name
        ready()
        assert page.locator(".site-pin").count() == 1
        print(
            row["province_code"],
            name,
            lat,
            lon,
            d["total_recommendations"],
            "PASS",
            flush=True,
        )

    # Delay one genuine response, then select a different province before it completes.
    page.evaluate("""() => {
      const original = window.fetch;
      window.fetch = async (...args) => {
        const result = await original(...args);
        if(String(args[0]).endsWith('/resolve') && JSON.parse(args[1].body).latitude===11.5564){
          await result.clone().json();
          document.body.dataset.delayed = 'true';
          await new Promise(done=>setTimeout(done,650));
        }
        return result;
      }
    }""")
    choose("Phnom Penh")
    page.wait_for_selector("body[data-delayed=true]")
    choose("Kep")
    choose("Mondul Kiri")
    page.wait_for_timeout(850)
    assert "139 recorded" in page.inner_text("#site-status")
    assert value("province") == "Mondul Kiri" and value("longitude") == "107.1881"
    for key in [
        "location-analysis",
        "competition-analysis",
        "compare-businesses",
        "business-cluster",
    ]:
        page.click(f'nav a[href="#{key}"]')
        page.wait_for_selector(f'nav a.active[href="#{key}"]')
        ready()
        body, data = analyze(key)
        assert body["province"] == "Mondul Kiri" and body["radius_m"] == 5000
        assert body["latitude"] == 12.4558 and body["longitude"] == 107.1881
        if key == "location-analysis":
            assert data["nearby_pois"] == 139

    # Map click, actual marker drag, manual reverse resolution and no-record lookup.
    page.click("nav a[href='#location-analysis']")
    ready()
    click("whole")
    click("near")
    page.locator("#picker").scroll_into_view_if_needed()
    page.locator("#picker").click(position={"x": 125, "y": 125})
    ready()
    assert value("latitude") != "12.4558" and value("province") == "Mondul Kiri"
    start = value("longitude")
    box = page.locator(".site-pin").bounding_box()
    x, y = box["x"] + 16, box["y"] + 18
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 30, y + 15, steps=15)
    page.mouse.up()
    ready()
    assert value("longitude") != start
    page.click("#site summary")
    page.fill("[name=latitude]", "11.5564")
    page.fill("[name=longitude]", "104.9282")
    ready()
    assert value("province") == "Phnom Penh"
    page.select_option("[name=radius_m]", "500")
    ready()
    assert value("longitude") == "104.9282"
    page.fill("[name=latitude]", "0")
    page.fill("[name=longitude]", "0")
    page.wait_for_selector("#site-status.site-warning")
    assert not value("province") and page.is_disabled(".run")
    click("gps")
    ready()
    assert value("province") == "Mondul Kiri" and not page.inner_text("#alert")
    page.fill("[name=latitude]", "12.52")
    page.fill("[name=longitude]", "107.18")
    ready()
    assert "0 recorded places" in page.inner_text("#site-status")
    payload, data = analyze("location-analysis")
    assert data["nearby_pois"] == 0 and data["province"] == "Mondul Kiri"
    click("expand")
    ready()
    assert value("radius_m") == "1000" and value("latitude") == "12.52"
    click("reset")
    ready()
    assert value("latitude") == "12.4558" and value("longitude") == "107.1881"
    page.set_viewport_size({"width": 390, "height": 844})
    page.select_option("#language", "km")
    page.wait_for_selector("#site[data-ready=true]")
    assert "មណ្ឌលគិរី" in page.inner_text("[name=province]")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print(
        "Rapid changes, cross-page selection, map, drag, manual, GPS, no coverage, reset and Khmer mobile PASS"
    )
    browser.close()
