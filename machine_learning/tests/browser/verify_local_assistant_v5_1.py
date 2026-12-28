from playwright.sync_api import sync_playwright
from pathlib import Path
import json, os

out = Path("reports/v5_1")
qs = json.loads((out / "questions.json").read_bytes())
phase = os.getenv("TRACE_PHASE", "after")
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    for w in [1440] if phase == "before" else [1440, 390]:
        p = b.new_page(viewport=dict(width=w, height=900))
        errors = []
        p.on("pageerror", lambda ex: errors.append(str(ex)))
        p.goto("http://127.0.0.1:8135/ui#assistant", wait_until="networkidle")
        traces = []
        for i, msg in enumerate(
            [qs[0], "Find registered companies named ZZZX000 in Phnom Penh", qs[0]]
        ):
            p.locator("#vfAsk textarea").fill(msg)
            with p.expect_response("**/api/v5/chat/stream", timeout=90000) as event:
                p.locator("#vfAsk .primary").click()
            r = event.value
            body = r.text()
            p.wait_for_timeout(450)
            data = (
                json.loads(body.split("event: result\ndata: ")[-1].strip())
                if "event: result" in body
                else {"error": body[-180:]}
            )
            traces.append(
                dict(
                    payload=r.request.post_data_json,
                    response=data,
                    empty_tables=p.locator("#vfLog table:not(:has(tbody tr))").count(),
                )
            )
            (out / f"{phase}_{w}.json").write_text(
                json.dumps(traces, ensure_ascii=False, indent=2), "utf8"
            )
            print(
                w,
                i,
                data.get("intent"),
                data.get("tools"),
                data.get("missing"),
                traces[-1]["empty_tables"],
                flush=True,
            )
            if phase == "after":
                assert not errors and not traces[-1]["empty_tables"]
                assert p.evaluate("document.documentElement.scrollWidth") <= w + 1
                if i != 1:
                    assert len(data["data"]["recommendations"]) == 3
                    assert (
                        p.locator("#vfLog article").last.locator(".sr-option").count()
                        == 3
                    )
                if i == 0:
                    p.screenshot(path=f".workbook/v51/chat{w}.png")
        if phase == "after":
            p.locator('[data-ai="new"]').click()
            p.locator("#vfAsk textarea").fill(qs[0])
            p.locator("#vfAsk .primary").click()
            p.locator('[data-ai="stop"]').click()
            p.locator("#vfAsk .primary").wait_for()
            assert not p.locator("#vfLog article").count()
            p.locator("#vfAsk textarea").fill(
                "Explain <img src=x onerror=alert(1)> zzz1234"
            )
            p.locator("#vfAsk .primary").click()
            p.locator("#vfLog article").wait_for(timeout=90000)
            assert not p.locator("#vfLog .question img").count()
            p.locator('[data-ai="retry"]').click()
            p.locator("#vfAsk .primary").wait_for(timeout=90000)
            assert p.locator("#vfLog article").count() == 1
            assert not errors, errors
            print("stop, escape and retry passed", w, flush=True)
        p.close()
    b.close()
