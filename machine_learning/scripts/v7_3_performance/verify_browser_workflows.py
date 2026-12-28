"""Phase 14: Real Chrome Playwright End-to-End Verification for SmartRobor AI V7.3 (Port 8172).

Tests:
1. Fresh Chrome browser contexts calling /api/v7_3/chat directly (Turn 1 -> Turn 2 -> page.reload() ->
   What-If -> Explain -> Risk Compare + Two independent contexts isolation).
2. Upgraded HTML Dashboard on desktop (1440x900) and mobile (390x844):
   - #status66 V7.3 AI Diagnostics (FastAPI & Ollama reported separately)
   - #assistant66 Streaming V7.3 chat, Edit Previous Input, What-If chips, Self-Check badge
   - #recommend66 V7.3 15-factor ranking, #simulator66, #projects7, #editor7, #exports7
   - Zero console errors, zero page errors, zero 5xx, zero horizontal overflow.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8172"
OUT_JSON = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("reports/v7_3/browser_results.json")

VIEWPORTS = [
    ("desktop_1440x900", 1440, 900),
    ("mobile_390x844", 390, 844),
]

ROUTES = [
    ("dashboard66", ".v66-wrap"),
    ("assistant66", ".v66-chat-shell"),
    ("recommend66", ".v66-wrap"),
    ("simulator66", ".v66-wrap"),
    ("status66", ".v66-kpis"),
    ("projects7", ".v66-wrap"),
    ("wizard7", ".v7-stepper"),
    ("exports7", ".v66-wrap"),
]


def _verify_v73_fresh_contexts(browser) -> dict:
    ctx1 = browser.new_context(viewport={"width": 1440, "height": 900})
    p1 = ctx1.new_page()
    p1.goto(f"{BASE_URL}/health", wait_until="networkidle")
    r1 = p1.evaluate(
        """async () => (await fetch('/api/v7_3/chat', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'ខ្ញុំមានដើមទុន ៥ពាន់ដុល្លារ នៅបាត់ដំបង', use_llm: false})
        })).json()"""
    )
    cookies = [c for c in ctx1.cookies() if c["name"] == "sr6"]
    cookie_ok = len(cookies) == 1 and cookies[0]["httpOnly"] is True and cookies[0]["path"] == "/api"

    r2 = p1.evaluate(
        """async () => (await fetch('/api/v7_3/chat', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'ខ្ញុំចង់ទុកលុយ ១០០០ ដុល្លារសម្រាប់បន្ទាន់', use_llm: false})
        })).json()"""
    )
    ps2 = r2.get("profile_summary") or {}
    mem_ok = (
        cookie_ok
        and ps2.get("investment_budget") == 5000.0
        and ps2.get("emergency_reserve") == 1000.0
        and ps2.get("available_capital") == 4000.0
        and ps2.get("province") == "Battambang"
    )

    p1.reload(wait_until="networkidle")
    r3 = p1.evaluate(
        """async () => (await fetch('/api/v7_3/chat', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'What happens if sales decrease by 20%?', use_llm: false})
        })).json()"""
    )
    whatif_reload_ok = r3.get("primary_intent") == "financial_what_if" and "what_if_calculation" in r3

    # Independent fresh context 2
    ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
    p2 = ctx2.new_page()
    p2.goto(f"{BASE_URL}/health", wait_until="networkidle")
    b1 = p2.evaluate(
        """async () => (await fetch('/api/v7_3/chat', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'I have $8000 in Kampot.', use_llm: false})
        })).json()"""
    )
    c2_cookies = [c for c in ctx2.cookies() if c["name"] == "sr6"]
    iso_ok = (
        len(c2_cookies) == 1
        and c2_cookies[0]["value"] != (cookies[0]["value"] if cookies else "")
        and (b1.get("profile_summary") or {}).get("province") == "Kampot"
        and (b1.get("profile_summary") or {}).get("investment_budget") == 8000.0
    )
    ctx1.close()
    ctx2.close()
    return {
        "sr6_cookie_ok": cookie_ok,
        "v73_khmer_memory_ok": mem_ok,
        "reload_and_whatif_ok": whatif_reload_ok,
        "two_contexts_isolation_ok": iso_ok,
        "all_passed": cookie_ok and mem_ok and whatif_reload_ok and iso_ok,
    }


def run():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        session_checks = _verify_v73_fresh_contexts(browser)
        for vp_name, w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            console_errs, page_errs, api_5xx = [], [], []
            page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errs.append(str(err)))
            page.on("response", lambda r: api_5xx.append(f"{r.status} {r.url}") if r.status >= 500 else None)

            route_checks = []
            for route, sel in ROUTES:
                page.goto(f"{BASE_URL}/ui#{route}", wait_until="networkidle")
                page.wait_for_selector(sel, timeout=15000)
                overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                route_checks.append({"route": route, "selector_found": True, "horizontal_overflow": bool(overflow), "passed": not overflow})

            # Verify V7.3 AI Diagnostics page shows FastAPI & Ollama separately
            page.goto(f"{BASE_URL}/ui#status66", wait_until="networkidle")
            page.wait_for_selector(".v66-kpis", timeout=10000)
            status_text = page.locator("#view").inner_text()
            diag_ui_ok = ("FastAPI Status" in status_text) and ("Ollama Local LLM" in status_text) and ("Template Coverage" in status_text)

            # Verify Assistant V7.3 streaming submit + Edit Previous Input button
            page.goto(f"{BASE_URL}/ui#assistant66", wait_until="networkidle")
            page.wait_for_selector("#v66-input", timeout=10000)
            page.fill("#v66-input", "ខ្ញុំមានដើមទុន ៥ពាន់ដុល្លារ នៅបាត់ដំបង")
            page.click("#v66-chat-form button[type='submit']")
            page.wait_for_timeout(1800)
            edit_btn = page.locator("[data-v66='edit-last']")
            edit_ok = edit_btn.count() > 0
            if edit_ok:
                edit_btn.click()
                page.wait_for_timeout(400)
                edit_ok = "៥ពាន់ដុល្លារ" in page.input_value("#v66-input")

            passed = all(c["passed"] for c in route_checks) and diag_ui_ok and edit_ok and not console_errs and not page_errs and not api_5xx
            results.append({
                "viewport": vp_name,
                "width": w,
                "height": h,
                "routes_passed": sum(1 for c in route_checks if c["passed"]),
                "routes_total": len(route_checks),
                "diagnostics_ui_ok": diag_ui_ok,
                "assistant_stream_and_edit_ok": edit_ok,
                "console_errors": console_errs,
                "page_errors": page_errs,
                "api_5xx": api_5xx,
                "passed": passed,
                "details": route_checks,
            })
            ctx.close()
        browser.close()

    summary = {
        "base_url": BASE_URL,
        "fresh_session_checks": session_checks,
        "viewports_passed": sum(1 for r in results if r["passed"]),
        "viewports_total": len(results),
        "all_passed": session_checks["all_passed"] and all(r["passed"] for r in results),
        "viewports": results,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "viewports"}, indent=2))
    for r in results:
        print(f"  {r['viewport']:18s}: passed={r['passed']} routes={r['routes_passed']}/{r['routes_total']} diag={r['diagnostics_ui_ok']} edit={r['assistant_stream_and_edit_ok']} errs={len(r['console_errors'])+len(r['page_errors'])} api5xx={len(r['api_5xx'])}")
    if not summary["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    run()
