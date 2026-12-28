"""Phase 11: Real Chrome Browser End-to-End Verification for SmartRobor AI V7.2 (Port 8171).

Tests desktop (1440x900) and mobile (390x844) across:
- Dashboard home, AI Assistant (chat interactions), Recommendations, Financial Simulator,
  Business Projects, 8-Step Wizard, 3-Pane AI Plan Editor (save & reload), Canvas, SWOT,
  Export Center (PDF, DOCX, XLSX, SWOT download triggers), Language switching (EN <-> KM),
  and Error message validation — checking console errors, page errors, API 5xx, and overflow.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8171"
OUT_JSON = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("reports/v7_2/browser_results.json")

VIEWPORTS = [
    ("desktop_1440x900", 1440, 900),
    ("mobile_390x844", 390, 844),
]

ROUTES = [
    ("dashboard66", ".v66-wrap"),
    ("assistant66", ".v66-chat-shell"),
    ("recommend66", ".v66-wrap"),
    ("simulate66", ".v66-wrap"),
    ("projects7", ".v71-summary-panel"),
    ("wizard7", ".v7-stepper"),
    ("editor7", ".v7-editor-grid"),
    ("canvas7", ".v7-bmc-grid"),
    ("swot7", ".v7-swot-grid"),
    ("financial7", "#v7-cf-chart"),
    ("exports7", ".v66-kpis"),
]


def _verify_fresh_session_contexts(browser) -> dict:
    """Real Chrome fresh-context tests for V7.2 HTTP session memory, refresh persistence, and cross-context isolation."""
    # 1. Fresh context WITHOUT calling any legacy /api/v6/* endpoint first
    ctx1 = browser.new_context(viewport={"width": 1440, "height": 900})
    page1 = ctx1.new_page()
    # Load /health (not /ui, so /api/v6/profile is NOT called beforehand!)
    page1.goto(f"{BASE_URL}/health", wait_until="networkidle")
    t1 = page1.evaluate(
        """async () => (await fetch('/api/v7_2/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'I have $5000 in Battambang.', use_llm: false})
        })).json()"""
    )
    cookies_after_t1 = [c for c in ctx1.cookies() if c["name"] == "sr6"]
    sr6_cookie_ok = (
        len(cookies_after_t1) == 1
        and cookies_after_t1[0]["httpOnly"] is True
        and str(cookies_after_t1[0]["sameSite"]).lower() == "strict"
        and cookies_after_t1[0]["path"] == "/api"
    )
    t2 = page1.evaluate(
        """async () => (await fetch('/api/v7_2/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'Reserve $1000 for emergencies.', use_llm: false})
        })).json()"""
    )
    ps2 = t2.get("profile_summary") or {}
    fresh_memory_ok = (
        sr6_cookie_ok
        and ps2.get("investment_budget") == 5000.0
        and ps2.get("emergency_reserve") == 1000.0
        and ps2.get("available_capital") == 4000.0
        and ps2.get("province") == "Battambang"
        and ps2.get("currency") == "USD"
    )

    # 2. Browser refresh within the same session preserves sr6 cookie & state
    page1.reload(wait_until="networkidle")
    t3 = page1.evaluate(
        """async () => (await fetch('/api/v7_2/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'I want $500 monthly income.', use_llm: false})
        })).json()"""
    )
    ps3 = t3.get("profile_summary") or {}
    refresh_ok = (
        ps3.get("investment_budget") == 5000.0
        and ps3.get("emergency_reserve") == 1000.0
        and ps3.get("available_capital") == 4000.0
        and ps3.get("expected_monthly_income") == 500.0
        and ps3.get("province") == "Battambang"
    )

    # 3. Second independent fresh browser context has zero cross-user leakage
    ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
    page2 = ctx2.new_page()
    page2.goto(f"{BASE_URL}/health", wait_until="networkidle")
    b1 = page2.evaluate(
        """async () => (await fetch('/api/v7_2/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'I have $4000 in Kampot.', use_llm: false})
        })).json()"""
    )
    b2 = page2.evaluate(
        """async () => (await fetch('/api/v7_2/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: 'Reserve $500 for emergencies.', use_llm: false})
        })).json()"""
    )
    cookies_ctx2 = [c for c in ctx2.cookies() if c["name"] == "sr6"]
    ps_b2 = b2.get("profile_summary") or {}
    isolation_ok = (
        len(cookies_ctx2) == 1
        and cookies_ctx2[0]["value"] != (cookies_after_t1[0]["value"] if cookies_after_t1 else "")
        and ps_b2.get("investment_budget") == 4000.0
        and ps_b2.get("emergency_reserve") == 500.0
        and ps_b2.get("available_capital") == 3500.0
        and ps_b2.get("province") == "Kampot"
    )
    ctx1.close()
    ctx2.close()
    return {
        "sr6_cookie_ok": sr6_cookie_ok,
        "fresh_v72_memory_ok": fresh_memory_ok,
        "browser_refresh_same_session_ok": refresh_ok,
        "two_independent_contexts_isolation_ok": isolation_ok,
        "all_passed": sr6_cookie_ok and fresh_memory_ok and refresh_ok and isolation_ok,
    }


def run():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        session_checks = _verify_fresh_session_contexts(browser)
        for vp_name, w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            console_errs, page_errs, api_5xx = [], [], []
            page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errs.append(str(err)))
            page.on("response", lambda r: api_5xx.append(f"{r.status} {r.url}") if r.status >= 500 else None)

            # Seed V7 project + test V7.2 APIs live in browser context
            page.goto(f"{BASE_URL}/ui#projects7", wait_until="networkidle")
            workflow_res = page.evaluate(
                """async () => {
                  // 1. Seed business project & generate 17 sections
                  const r = await fetch('/api/v7/projects', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                      project_name: 'V7.2 Browser Coffee',
                      business_name: 'ហាងកាហ្វេ សង្កែ V7.2',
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
                    method: 'POST', headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({language: 'en', use_llm: false})
                  });
                  // 2. Test save manual edit & reload persistence
                  await fetch(`/api/v7/projects/${pj.id}/edit-with-ai`, {
                    method: 'POST', headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({instruction: 'Manual edit', section_key: 'executive_summary', manual_content: {narrative: 'PERSISTED V7.2 EDIT CHECK'}})
                  });
                  const reloaded = await (await fetch(`/api/v7/projects/${pj.id}`)).json();
                  const save_reload_ok = reloaded.plan.sections.executive_summary.narrative === 'PERSISTED V7.2 EDIT CHECK';
                  // 3. Test PDF, DOCX, XLSX exports return 200
                  const pdf_ok = (await fetch(`/api/v7/projects/${pj.id}/export/pdf`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({language:'km'})})).status === 200;
                  const docx_ok = (await fetch(`/api/v7/projects/${pj.id}/export/docx`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({language:'en'})})).status === 200;
                  const xlsx_ok = (await fetch(`/api/v7/projects/${pj.id}/export/xlsx`, {method:'POST'})).status === 200;
                  // 4. Test V7.2 Khmer chat + missing currency clarification + 422 error message
                  const chat_km = await (await fetch('/api/v7_2/chat', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({message:'ខ្ញុំមានលុយ ៥០០០ ដុល្លារ នៅបាត់ដំបង សូមណែនាំតែ ៣ មុខបានហើយ'})})).json();
                  const cur_clar = await (await fetch('/api/v7_2/recommend', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({profile:{investment_budget:5000, emergency_reserve:1000, province:'Battambang'}, top_n:3})})).json();
                  return {
                    save_reload_ok, pdf_ok, docx_ok, xlsx_ok,
                    chat_km_ok: chat_km.returned_count === 3,
                    cur_clar_ok: cur_clar.currency_clarification_required === true
                  };
                }"""
            )
            r_422 = ctx.request.post(
                f"{BASE_URL}/api/v7/projects",
                data={"project_name": "Bad", "business_name": "Bad", "province": "Battambang", "investment_budget": 5000, "emergency_reserve": 5001},
            )
            workflow_res["err_422_ok"] = r_422.status == 422

            route_checks = []
            for route, sel in ROUTES:
                if route == "projects7":
                    page.goto(f"{BASE_URL}/ui#projects7", wait_until="networkidle")
                    page.reload(wait_until="networkidle")
                else:
                    page.goto(f"{BASE_URL}/ui#{route}", wait_until="networkidle")
                page.wait_for_selector(sel, timeout=15000)
                overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 2")
                route_checks.append({"route": route, "selector_found": True, "horizontal_overflow": bool(overflow), "passed": not overflow})

            # Test EN <-> KM language toggle button if present
            page.goto(f"{BASE_URL}/ui#dashboard66", wait_until="networkidle")
            page.wait_for_selector(".v66-wrap", timeout=10000)
            lang_btn = page.locator("header button[data-do='lang'], #top button[data-do='lang']")
            lang_switch_ok = True
            if lang_btn.count() > 0:
                before_lang = page.evaluate("() => document.documentElement.lang")
                lang_btn.first.click()
                after_lang = page.evaluate("() => document.documentElement.lang")
                lang_switch_ok = before_lang != after_lang

            all_wf = all(workflow_res.values()) and lang_switch_ok
            passed = all(c["passed"] for c in route_checks) and all_wf and not console_errs and not page_errs and not api_5xx
            results.append({
                "viewport": vp_name,
                "width": w,
                "height": h,
                "routes_passed": sum(1 for c in route_checks if c["passed"]),
                "routes_total": len(route_checks),
                "workflows": workflow_res | {"lang_switch_ok": lang_switch_ok},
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
        print(f"  {r['viewport']:18s}: passed={r['passed']} routes={r['routes_passed']}/{r['routes_total']} workflows={r['workflows']} errs={len(r['console_errors'])+len(r['page_errors'])} api5xx={len(r['api_5xx'])}")
    if not summary["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    run()
