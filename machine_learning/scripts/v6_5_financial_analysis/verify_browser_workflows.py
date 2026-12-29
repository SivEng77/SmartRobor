import json
import os
import secrets
import socket
import tempfile
import threading
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright

from src.directory import ROOT

out = ROOT / "reports/v6_5"
checks = []
with (
    tempfile.TemporaryDirectory(dir=ROOT / ".workbook") as tmp,
    socket.socket() as sock,
    sync_playwright() as pw,
):
    token = secrets.token_hex(32)
    os.environ.update(
        V65_SURVEY_DB=str(Path(tmp) / "test.sqlite"),
        V6_DB=str(Path(tmp) / "memory.sqlite"),
        SMARTROBOR_RESEARCH_TOKEN=token,
    )
    from api.main import app

    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    worker = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    worker.start()
    url = "http://127.0.0.1:" + str(sock.getsockname()[1]) + "/ui"
    try:
        b = pw.chromium.launch(channel="chrome", headless=True)
        for width in [1440, 390]:
            p = b.new_page(viewport={"width": width, "height": 900})
            p.set_default_timeout(9000)
            errors = []
            p.on("pageerror", lambda x: errors.append(str(x)))
            p.on(
                "response",
                lambda r: (
                    errors.append(str(r.status) + r.url) if r.status >= 400 else None
                ),
            )

            def click(k):
                p.locator('[data-lab="' + k + '"]').click()

            def done():
                p.get_by_text(
                    "Done", exact=True
                ).first.wait_for()

            for name in "advisor profile6 fit saved simulation screen supply explore overview65 inventory65 quality65 taxonomy65 finance65 collect65 responses65 import65 validate65 mapping65 sources65 versions65 models65 search65 season65".split():
                print(width, name, flush=True)
                p.goto(url + "#" + name, wait_until="networkidle")
                if name.endswith("65"):
                    p.wait_for_selector("#lbody", state="attached")
                    p.wait_for_timeout(400)
                else:
                    p.wait_for_selector("#six #status6", state="attached")
                if name == "advisor":
                    p.fill("#chat6 textarea", "ខ្ញុំមានដើមទុន ៥០០០ ដុល្លារ នៅខេត្តបាត់ដំបង")
                    p.click("#chat6 .primary")
                    p.wait_for_selector(".answer")
                if name == "fit":
                    p.wait_for_selector("#out6 article")
                if name == "overview65":
                    p.wait_for_selector("#plots canvas")
                    assert p.locator("#plots canvas").count() == 7
                if name == "collect65":
                    p.select_option("[name=category]", "cafe")
                    p.select_option("[name=province]", "Kampot")
                    p.select_option("[name=currency]", "USD")
                    p.once("dialog", lambda d: d.accept())
                    click("draft")
                    click("load")
                    for i in range(5):
                        p.click("#survey65 .primary")
                    p.check("[name=consent]")
                    p.click("#survey65 .primary")
                    p.wait_for_selector("[data-lab=reset]")
                if name == "responses65":
                    p.fill("#secret", token)
                    click("login")
                    p.locator('[data-lab$="|approved"]').first.click()
                    done()
                    with p.expect_download() as event:
                        click("export")
                    assert "cafe" in event.value.path().read_text()
                if name == "import65":
                    p.set_input_files(
                        "#lfile",
                        dict(
                            name="sample.csv",
                            mimeType="text/csv",
                            buffer=b"category,province,consent\ncafe,Kampot,true"
                            if width == 1440
                            else b"category,province,consent\ncafe,Kep,true",
                        ),
                    )
                    click("preview")
                    click("confirm")
                    p.get_by_text("1 submitted for review").wait_for()
                if name == "mapping65":
                    p.locator('[data-lab$="|reject"]').first.click()
                    done()
                if name == "versions65":
                    click("diff")
                    p.wait_for_selector("#diff table")
                if name == "models65":
                    p.wait_for_selector("#plots canvas")
                    assert p.locator("#plots canvas").count() == 5
                    if width == 1440 and p.locator("#model65").count():
                        click("probe")
                        p.wait_for_selector("#probeResult table", timeout=90000)
                if name == "search65":
                    p.fill("[name=query]", "working capital")
                    p.select_option("[name=mode]", "bm25")
                    p.click("#searchlab button")
                    p.locator('[data-lab^="vote|"]').first.click()
                    done()
                if name == "season65":
                    p.fill("[name=business_type]", "Synthetic software test")
                    for box in p.locator("#seasonlab input[type=number]").all():
                        box.fill("1")
                    p.click("#seasonlab button")
                    p.wait_for_selector("#seasonresult table")
                p.wait_for_timeout(170)
                if name in ("overview65", "collect65", "models65", "advisor"):
                    p.screenshot(path=str(out / f"{name}-{width}.png"))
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
                (out / "browser.json").write_text(json.dumps(checks, indent=1))
            p.close()
        b.close()
        assert all(not x["errors"] and x["overflow"] == 0 for x in checks)
    except Exception:
        print(p.locator("main").inner_text()[:250], errors, flush=True)
        raise
    finally:
        server.should_exit = True
        worker.join(6)
