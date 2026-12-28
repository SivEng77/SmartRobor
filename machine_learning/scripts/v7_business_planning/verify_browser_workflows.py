"""SmartRobor AI V7 Real Chrome/Playwright Browser Verification (Desktop 1440px & Mobile 390px)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/v7"

V7_VIEWS = [
    "projects7",
    "wizard7",
    "editor7",
    "canvas7",
    "swot7",
    "marketing7",
    "financial7",
    "suppliers7",
    "roadmap7",
    "exports7",
]


def run_browser_v7(base_url: str = "http://127.0.0.1:8169/ui") -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    console_errors = []
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for width, height in [(1440, 900), (390, 844)]:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.on("pageerror", lambda err: page_errors.append(f"{width}px: {err}"))
            page.on(
                "console",
                lambda msg: console_errors.append(f"{width}px: {msg.text}")
                if msg.type == "error"
                else None,
            )

            # Seed one real project through the 8-step wizard on desktop so all V7 views show live project data
            if width == 1440:
                page.goto(f"{base_url}#wizard7", wait_until="networkidle", timeout=20000)
                page.wait_for_selector(".v7-stepper", timeout=10000)
                page.click("[data-v7='wiz-jump|2']")
                page.fill("input[name='project_name']", "Battambang Coffee V7 Test")
                page.fill("input[name='business_name']", "Sangker Coffee Studio")
                page.click("[data-v7='wiz-jump|8']")
                page.wait_for_selector("#v7-wizard-form button[type='submit']", timeout=8000)
                page.click("#v7-wizard-form button[type='submit']")
                page.wait_for_selector(".v7-editor-grid", timeout=15000)
                results.append({"view": "interactive_wizard_to_17_sections", "width": width, "passed": True})

            for view in V7_VIEWS:
                t0 = time.perf_counter()
                page.goto(f"{base_url}#{view}", wait_until="networkidle", timeout=20000)
                page.wait_for_selector(".v66-wrap", timeout=10000)
                page.wait_for_timeout(150)
                overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                text_len = page.evaluate("() => (document.querySelector('#view')?.innerText || '').trim().length")
                results.append(
                    {
                        "view": view,
                        "width": width,
                        "height": height,
                        "ms": round((time.perf_counter() - t0) * 1000, 1),
                        "overflow": bool(overflow),
                        "text_length": int(text_len),
                        "passed": (not overflow) and text_len > 25,
                    }
                )
                if view in ("projects7", "wizard7", "canvas7", "financial7", "exports7"):
                    page.screenshot(path=str(OUT / f"{view}-{width}.png"), full_page=False)

            context.close()
        browser.close()

    summary = {
        "base_url": base_url,
        "total_checks": len(results),
        "passed_checks": sum(1 for r in results if r["passed"]),
        "failed_checks": sum(1 for r in results if not r["passed"]),
        "page_errors": page_errors,
        "console_errors": console_errors,
        "results": results,
    }
    (OUT / "browser_v7.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    return summary


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8169/ui"
    res = run_browser_v7(url)
    sys.exit(0 if res["failed_checks"] == 0 and not res["page_errors"] else 1)
