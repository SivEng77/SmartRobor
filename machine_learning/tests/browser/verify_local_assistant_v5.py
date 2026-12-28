from playwright.sync_api import sync_playwright
import os, json
from pathlib import Path

questions = json.loads(Path("datasets/v5/questions.json").read_bytes())
profile = next(q["context"] for q in questions if "context" in q)

base = os.getenv("SMARTROBOR_URL", "http://127.0.0.1:8000") + "/ui#"
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    for w in [1440, 390]:
        p = b.new_page(viewport=dict(width=w, height=890))
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "response",
            lambda r: errors.append(str(r.status) + r.url) if r.status >= 400 else None,
        )
        for key in [
            "suppliers",
            "knowledge",
            "settings",
            "ai-evaluation",
            "reports",
            "assistant",
        ]:
            p.goto(base + key, wait_until="networkidle")
            p.wait_for_timeout(350)
            print(
                w,
                key,
                p.locator("main").inner_text()[:45],
                p.evaluate("document.documentElement.scrollWidth"),
                flush=True,
            )
            assert p.evaluate("document.documentElement.scrollWidth") <= w + 1
        p.locator("#vfAsk textarea").fill(
            "Find registered technology companies in Phnom Penh"
        )
        p.locator("#vfAsk .primary").click()
        p.locator("#vfLog").get_by_text(
            "Operation unverified", exact=False
        ).first.wait_for(timeout=90000)
        p.locator('[data-ai="new"]').click()
        assert not p.locator("#vfLog article").count()
        p.locator("#vfSession").select_option("0")
        p.locator("#vfLog article").first.wait_for()
        p.locator('[data-ai="clear"]').click()
        assert not p.locator("#vfLog article").count()
        p.goto(base + "settings")
        p.locator("#vfLLM").uncheck()
        p.locator("#vfRag").uncheck()
        p.goto(base + "reports")
        for key, value in profile.items():
            control = p.locator("#vfProfile [name=" + key + "]")
            if key in ("province", "currency"):
                control.select_option(str(value))
            else:
                control.fill(str(value))
        p.locator('[data-ai="preview"]').click()
        p.locator("#vfPreview canvas").wait_for()
        assert p.locator("#vfPreview > section > details").count() == 17
        with p.expect_download() as event:
            p.locator('[data-ai="export-json"]').click()
        assert len(json.loads(event.value.path().read_bytes())["sections"]) == 17
        print("preview, export and sessions passed", w, flush=True)
        assert not errors, errors
        p.close()
    b.close()
