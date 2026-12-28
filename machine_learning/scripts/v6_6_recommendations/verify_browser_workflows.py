"""SmartRobor AI V6.6 Real Chrome/Playwright Browser Verification (Desktop 1440px & Mobile 390px)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/v6_6"

VIEWS = [
    "dashboard66",
    "assistant66",
    "recommend66",
    "finance66",
    "simulator66",
    "categories66",
    "models66",
    "evidence66",
    "status66",
    "settings66",
    "previous66",
]


def run_browser_checks(base_url: str = "http://127.0.0.1:8168/ui") -> dict:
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

            for view in VIEWS:
                url = f"{base_url}#{view}"
                t0 = time.perf_counter()
                page.goto(url, wait_until="networkidle", timeout=20000)
                page.wait_for_selector(".v66-wrap", timeout=10000)
                page.wait_for_timeout(150)
                overflow = page.evaluate(
                    "() => document.documentElement.scrollWidth > window.innerWidth + 2"
                )
                text_len = page.evaluate("() => (document.querySelector('#view')?.innerText || '').trim().length")
                results.append(
                    {
                        "view": view,
                        "width": width,
                        "height": height,
                        "ms": round((time.perf_counter() - t0) * 1000, 1),
                        "overflow": bool(overflow),
                        "text_length": int(text_len),
                        "passed": (not overflow) and text_len > 20,
                    }
                )
                if view in ("dashboard66", "assistant66", "status66"):
                    page.screenshot(path=str(OUT / f"{view}-{width}.png"), full_page=False)

            # Interactive smoke test on desktop: Khmer Top 3 prompt in AI Assistant + Simulator
            if width == 1440:
                page.goto(f"{base_url}#assistant66", wait_until="networkidle")
                page.wait_for_timeout(300)
                page.fill(
                    "#v66-input",
                    "សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ",
                )
                page.click("#v66-chat-form button[type='submit']")
                page.wait_for_selector(".v66-rec-card", timeout=15000)
                card_count = page.locator(".v66-rec-card").count()
                page.screenshot(path=str(OUT / "assistant66-khmer-top3-1440.png"), full_page=True)
                results.append(
                    {
                        "view": "interactive_khmer_top3",
                        "width": width,
                        "height": height,
                        "card_count": card_count,
                        "passed": card_count == 3,
                    }
                )

                # Interactive Simulator test
                page.goto(f"{base_url}#simulator66", wait_until="networkidle")
                page.wait_for_timeout(300)
                page.click("#v66-sim-form button[type='submit']")
                page.wait_for_selector("#v66-sim-chart", timeout=10000)
                sim_ok = page.locator("#v66-sim-chart").is_visible()
                results.append(
                    {
                        "view": "interactive_universal_simulator",
                        "width": width,
                        "height": height,
                        "passed": bool(sim_ok),
                    }
                )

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
    (OUT / "browser_v66.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))
    return summary


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8168/ui"
    res = run_browser_checks(url)
    sys.exit(0 if res["failed_checks"] == 0 and not res["page_errors"] else 1)
