import json
import socket
import threading

import uvicorn
from playwright.sync_api import sync_playwright

from api.main import app
from src.directory import ROOT

out = ROOT / "reports/v6"
checks = []
with socket.socket() as sock, sync_playwright() as pw:
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    worker = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    worker.start()
    try:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        for width in [1440, 390]:
            p = browser.new_page(viewport={"width": width, "height": 900})
            p.set_default_timeout(6000)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            url = "http://127.0.0.1:" + str(sock.getsockname()[1]) + "/ui"
            for name in [
                "advisor",
                "profile6",
                "fit",
                "saved",
                "simulation",
                "screen",
                "supply",
                "explore",
            ]:
                p.goto(url + "#" + name, wait_until="networkidle")
                p.wait_for_selector("#six #status6", state="attached")
                if name == "advisor":
                    p.fill("#chat6 textarea", "I have $5,000 in Battambang")
                    p.click("#chat6 .primary")
                    p.wait_for_selector(".answer")
                if name == "profile6":
                    p.fill("[name=emergency_reserve]", "800")
                    p.click("#edit6 .primary")
                    p.get_by_text("Updated", exact=True).wait_for()
                if name == "fit":
                    p.locator('[data-six^="save|"]').first.click()
                    p.get_by_text("Done", exact=True).wait_for()
                if name == "saved":
                    assert "Find suppliers" in p.inner_text("#six")
                if name == "simulation":
                    for k, v in dict(
                        setup=100,
                        equipment=200,
                        inventory=100,
                        rent=150,
                        salary=100,
                        electricity=50,
                        transportation=0,
                        marketing=0,
                        other=0,
                        price=5,
                        product_cost=2,
                        customers=10,
                        days=20,
                        emergency_reserve=800,
                    ).items():
                        p.fill("#six [name=" + k + "]", str(v))
                    p.click("#sim6 .primary")
                    p.wait_for_selector("#cash6")
                if name == "screen":
                    p.click("[data-six=risk]")
                    p.wait_for_selector("#out6 table")
                if name == "supply":
                    p.click("#supply6 .primary")
                    p.wait_for_selector("#out6 h2")
                if name == "explore":
                    p.fill("#filter6", "cafe")
                    p.wait_for_selector("#out6 td")
                p.wait_for_timeout(200)
                checks.append(
                    dict(
                        width=width,
                        page=name,
                        overflow=p.evaluate(
                            "document.documentElement.scrollWidth-innerWidth"
                        ),
                        errors=errors.copy(),
                    )
                )
                print(checks[-1], flush=True)
                if name in ["advisor", "simulation"]:
                    p.screenshot(path=str(out / f"{name}-{width}.png"))
            p.close()
        (out / "browser.json").write_text(json.dumps(checks, indent=2))
        assert all(not r["errors"] and r["overflow"] <= 0 for r in checks)
    finally:
        server.should_exit = True
        worker.join(5)
