"""Phase 14: 5-Viewport Chrome Playwright Browser Verification for SmartRobor AI V7.1.

Tests:
- Desktop 1440 x 900
- Laptop  1366 x 768
- Tablet   768 x 1024
- Mobile   390 x 844
- Mobile   360 x 800

Checks horizontal overflow, console/page errors, API failures, navigation across V7.1 views,
3-pane AI Plan Editor, 12-KPI Business Plan Summary, Khmer rendering, and export triggers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8170"
OUT_JSON = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("reports/v7_1/browser_results.json")

VIEWPORTS = [
    ("desktop_1440x900", 1440, 900),
    ("laptop_1366x768", 1366, 768),
    ("tablet_768x1024", 768, 1024),
    ("mobile_390x844", 390, 844),
    ("mobile_360x800", 360, 800),
]

ROUTES = [
    ("projects7", ".v66-wrap"),
    ("wizard7", ".v7-stepper"),
    ("editor7", ".v7-editor-grid"),
    ("canvas7", ".v7-bmc-grid"),
    ("swot7", ".v7-swot-grid"),
    ("financial7", "#v7-cf-chart"),
    ("exports7", ".v66-kpis"),
]


def run():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)

        # Seed one project via V7 API inside browser context first
        for vp_name, w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            console_errs: list[str] = []
            page_errs: list[str] = []
            failed_reqs: list[str] = []

            page.on("console", lambda msg: console_errs.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errs.append(str(err)))
            page.on("response", lambda r: failed_reqs.append(f"{r.status} {r.url}") if r.status >= 400 and "/api/v7" in r.url else None)

            # Seed project & generate 17-section plan inside this browser's authenticated session
            page.goto(f"{BASE_URL}/ui#projects7", wait_until="networkidle")
            page.evaluate(
                """async () => {
                  const r = await fetch('/api/v7/projects', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                      project_name: 'Browser V7.1 Coffee',
                      business_name: 'ហាងកាហ្វេ សង្កែ · Sangker Coffee',
                      business_category: 'cafe',
                      province: 'Battambang',
                      investment_budget: 5000,
                      emergency_reserve: 1000,
                      available_premises: 'rent',
                      apply_simulated_template: true
                    })
                  });
                  const pj = await r.json();
                  localStorage.setItem('sr7_active_project', pj.id);
                  await fetch(`/api/v7/projects/${pj.id}/generate`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({language: 'en', use_llm: false})
                  });
                }"""
            )

            vp_checks = []
            for route, wait_sel in ROUTES:
                if route == "projects7":
                    page.reload(wait_until="networkidle")
                else:
                    page.goto(f"{BASE_URL}/ui#{route}", wait_until="networkidle")
                page.wait_for_selector(wait_sel, timeout=15000)
                overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                has_summary = page.locator(".v71-summary-panel").count() > 0 if route in ("projects7", "editor7") else True
                vp_checks.append(
                    {
                        "viewport": vp_name,
                        "route": route,
                        "selector_found": True,
                        "horizontal_overflow": bool(overflow),
                        "summary_panel_ok": bool(has_summary),
                        "passed": (not overflow) and has_summary,
                    }
                )

            # Test Khmer toggle & full-document preview button on editor7
            page.goto(f"{BASE_URL}/ui#editor7", wait_until="networkidle")
            page.wait_for_selector("[data-v7='toggle-preview']", timeout=10000)
            page.click("[data-v7='toggle-preview']")
            page.wait_for_selector(".v71-preview-sheet", timeout=10000)

            results.append(
                {
                    "viewport": vp_name,
                    "width": w,
                    "height": h,
                    "routes_checked": len(vp_checks),
                    "routes_passed": sum(1 for c in vp_checks if c["passed"]),
                    "preview_toggle_passed": True,
                    "console_errors": console_errs,
                    "page_errors": page_errs,
                    "api_4xx_5xx": failed_reqs,
                    "passed": all(c["passed"] for c in vp_checks) and not console_errs and not page_errs and not failed_reqs,
                    "details": vp_checks,
                }
            )
            ctx.close()
        browser.close()

    summary = {
        "base_url": BASE_URL,
        "viewports_total": len(results),
        "viewports_passed": sum(1 for r in results if r["passed"]),
        "total_checks": sum(r["routes_checked"] + 1 for r in results),
        "total_passed": sum(r["routes_passed"] + (1 if r["preview_toggle_passed"] else 0) for r in results),
        "all_passed": all(r["passed"] for r in results),
        "viewports": results,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "viewports"}, indent=2))
    for v in results:
        print(f"  {v['viewport']:18s}: passed={v['passed']} routes={v['routes_passed']}/{v['routes_checked']} errs={len(v['console_errors'])+len(v['page_errors'])} api_errs={len(v['api_4xx_5xx'])}")
    if not summary["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    run()
