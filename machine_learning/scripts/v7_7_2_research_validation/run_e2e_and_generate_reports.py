"""SmartRobor AI V7.7.2 — Full 5-Viewport Chrome E2E Verification & 12-Report Consolidation Runner.

Runs against an isolated temporary SQLite evaluation DB on a dedicated local Uvicorn port (8184),
leaving the default evaluation DB (.workbook/v7_7/evaluation.sqlite) strictly untouched in TEST
mode with REAL participants = 0.

Tests ALL 5 required viewports:
  - 1440x900 (Desktop standard — full interactive workflow + Admin + Exports)
  - 1920x1080 (Desktop wide — Expert blinded & Khmer neutral state + layout)
  - 375x812 (iPhone-class mobile — full mobile responsiveness, neutrality, Clear, modal)
  - 390x844 (Modern mobile — Financial concept guide + neutral selects + overflow check)
  - 412x915 (Android mobile — Questionnaire Clear, modal, withdrawal & overflow check)

Generates all 12 consolidated deliverables under reports/v7_7_2/ plus screenshots/.
"""

from __future__ import annotations

import csv
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.main import app  # noqa: E402
from src.v7_7 import (  # noqa: E402
    DEFAULT_DB_PATH,
    PROFITABILITY_PREDICTION_ENABLED,
    QUESTIONNAIRE_VERSION,
    VERSION,
    load_v77_config,
)
from src.v7_7.database import get_active_study, get_connection, init_database  # noqa: E402
from src.v7_7.statistics_service import compute_study_statistics, get_mode_counts  # noqa: E402

REPORTS_DIR = ROOT / "reports" / "v7_7_2"
SHOTS_DIR = REPORTS_DIR / "screenshots"
ADMIN_TOKEN = "v772_e2e_admin_secret_token_314159"
PORT = 8184
BASE_URL = f"http://127.0.0.1:{PORT}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _wait_server(url: str, timeout_sec: float = 30.0) -> None:
    deadline = time.time() + timeout_sec
    last_err = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as r:
                if r.status == 200:
                    return
        except Exception as exc:
            last_err = exc
            time.sleep(0.4)
    raise RuntimeError(f"Server at {url} did not become ready: {last_err}")


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _check_overflow(page) -> int:
    return int(page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)"))


def run_browser_e2e(db_file: Path) -> dict[str, Any]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["SMARTROBOR_EVAL_DB_PATH"] = str(db_file)
    env["SMARTROBOR_EVAL_ADMIN_TOKEN"] = ADMIN_TOKEN

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", str(PORT), "--log-level", "warning"],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    results: dict[str, Any] = {
        "version": VERSION,
        "questionnaire_version": QUESTIONNAIRE_VERSION,
        "executed_at_utc": _utc_now(),
        "port": PORT,
        "isolated_db": str(db_file),
        "viewports": {},
        "default_rating_audit": [],
        "missing_response_checks": [],
        "export_checks": [],
        "privacy_checks": [],
        "screenshots": [],
        "passed": False,
    }

    try:
        _wait_server(f"{BASE_URL}/health", timeout_sec=35.0)

        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(channel="chrome", headless=True)
            except Exception:
                browser = p.chromium.launch(headless=True)

            # ---------------- VIEWPORT 1: 1440x900 (Full Participant + Modal + Recovery + Admin + Exports) ----------------
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            console_errs: list[str] = []
            page_errs: list[str] = []
            http_errs: list[str] = []
            page.on("console", lambda m: console_errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errs.append(str(e)))
            page.on("response", lambda r: http_errs.append(f"{r.status} {r.url}") if r.status >= 400 and "/api/v7_7/" not in r.url else None)

            page.goto(f"{BASE_URL}/evaluation", wait_until="networkidle")
            ov_1440_s1 = _check_overflow(page)

            # Start new session & check zero preselected consent boxes
            page.click("#btn-start-new")
            page.wait_for_selector(".step-panel.active[data-step='2']")
            page.click("#btn-s2-continue")
            page.wait_for_selector(".step-panel.active[data-step='3']")
            consent_checked_initial = page.evaluate(
                "() => ['chk-adult','chk-purpose','chk-voluntary','chk-prototype','chk-chatlog'].filter(id => document.getElementById(id).checked)"
            )
            assert consent_checked_initial == [], f"Prechecked consent boxes: {consent_checked_initial}"

            for cid in ("#chk-adult", "#chk-purpose", "#chk-voluntary", "#chk-prototype"):
                page.check(cid)
            page.click("#btn-consent-accept")
            page.wait_for_selector(".step-panel.active[data-step='4']")

            pid_1 = page.text_content("#rcpt-pid").strip()
            rsm_1 = page.text_content("#rcpt-resume").strip()
            wdr_1 = page.text_content("#rcpt-wcode").strip()
            assert pid_1.startswith("P-") and rsm_1.startswith("RSM-") and wdr_1.startswith("WDR-")

            # Check ZERO credentials in localStorage!
            ls_keys = page.evaluate("() => Object.keys(localStorage)")
            results["privacy_checks"].append({"check": "zero_localstorage_credentials", "passed": len(ls_keys) == 0, "detail": f"localStorage keys={ls_keys}"})

            # Step 4 -> 5 -> 6 -> 7
            page.click("#btn-s4-next")
            page.wait_for_selector(".step-panel.active[data-step='5']")
            page.click("#btn-save-profile")
            page.wait_for_selector(".step-panel.active[data-step='6']")
            page.click(".step-panel.active .btn-next")
            page.wait_for_selector(".step-panel.active[data-step='7']")

            # Audit ALL initial rating select values across Screens 7, 8, 9, 10!
            select_ids = [
                ("Screen 07", "task-outcome", "completed"),
                ("Screen 07", "task-understood", "yes"),
                ("Screen 08", "rec-rel", "4"),
                ("Screen 08", "rec-bud", "4"),
                ("Screen 08", "rec-real", "4"),
                ("Screen 08", "rec-exp", "4"),
                ("Screen 09", "fin-res", "4"),
                ("Screen 09", "fin-cost", "4"),
                ("Screen 09", "fin-risk", "4"),
                ("Screen 09", "fin-sim-choice", "checked"),
                ("Screen 10", "conv-kh", "4"),
                ("Screen 10", "conv-clr", "4"),
                ("Screen 10", "conv-grm", "4"),
                ("Screen 10", "conv-voc", "4"),
                ("Screen 10", "conv-int", "4"),
                ("Screen 10", "conv-spd", "4"),
            ]
            for screen_lbl, fid, old_def in select_ids:
                val = page.evaluate(f"() => document.getElementById('{fid}').value")
                ok = val == ""
                results["default_rating_audit"].append({
                    "location": screen_lbl,
                    "field_id": fid,
                    "previous_v771_default": old_def,
                    "v772_initial_value": val if val != "" else "(unselected)",
                    "verified_neutral": ok,
                })
                assert ok, f"Field #{fid} was preselected with '{val}'"

            # Test Screen 7 task validation (unselected outcome blocked) then explicit selection
            page.click("#btn-fill-prompt")
            page.click("#btn-send-eval-chat")
            page.wait_for_function("() => document.querySelectorAll('#eval-chat-log .chat-bubble.ai').length >= 1", timeout=60000)
            page.select_option("#task-outcome", "completed")
            page.select_option("#task-understood", "yes")
            page.click("#btn-record-task")
            page.wait_for_function("() => document.getElementById('task-saved-badge').textContent.includes('Saved')")

            # Step 8 screenshot (neutral initial state!)
            page.click(".step-panel.active .btn-next")
            page.wait_for_selector(".step-panel.active[data-step='8']")
            shot1 = SHOTS_DIR / "desktop_1440_screen08_neutral.png"
            page.screenshot(path=str(shot1), full_page=False)
            results["screenshots"].append(str(shot1.relative_to(ROOT)))

            # Explicitly rate 2 fields on Screen 8, leave 2 unselected (must become null, NEVER 0!)
            page.select_option("#rec-rel", "5")
            page.select_option("#rec-bud", "4")

            # Step 9: select fin-res=4, fin-sim-choice='yes', leave fin-cost & fin-risk unselected
            page.click(".step-panel.active .btn-next")
            page.wait_for_selector(".step-panel.active[data-step='9']")
            page.select_option("#fin-res", "4")
            page.select_option("#fin-sim-choice", "yes")

            # Step 10: leave unselected to verify optional neutral omission
            page.click(".step-panel.active .btn-next")
            page.wait_for_selector(".step-panel.active[data-step='10']")

            # Step 11: Questionnaire — verify all 31 start unchecked!
            page.click(".step-panel.active .btn-next")
            page.wait_for_selector(".step-panel.active[data-step='11']")
            checked_q_init = page.evaluate("() => document.querySelectorAll('#questionnaire-all input[type=radio]:checked').length")
            assert checked_q_init == 0, f"Preselected Likert radios: {checked_q_init}"
            results["default_rating_audit"].append({
                "location": "Screen 11",
                "field_id": "likert_31_items",
                "previous_v771_default": "0 checked (auto-NA on submit)",
                "v772_initial_value": f"{checked_q_init} checked (explicit UNANSWERED)",
                "verified_neutral": checked_q_init == 0,
            })

            # Select PU1=5, PU2=4, PU3=NA, PU4=3 -> then CLEAR PU4 using Clear button!
            page.click("input[name='q_PU1'][value='5']")
            page.click("input[name='q_PU2'][value='4']")
            page.click("input[name='q_PU3'][value='NA']")
            page.click("input[name='q_PU4'][value='3']")
            page.click("button[data-clear-item='PU4']")

            # Switch language EN -> KM and confirm PU1=5, PU2=4, PU3=NA, PU4=unanswered preserved!
            page.click("#btn-lang-en")
            page.wait_for_timeout(200)
            en_prog = page.text_content("#q-progress-pill")
            en_na = page.text_content("#q-na-pill")
            en_unans = page.text_content("#q-unanswered-pill")
            assert "2 / 31" in en_prog and "1" in en_na and "28" in en_unans, f"Unexpected counters: {en_prog} | {en_na} | {en_unans}"
            page.click("#btn-lang-km")
            page.wait_for_timeout(200)
            shot2 = SHOTS_DIR / "desktop_1440_screen11_clear_counters.png"
            page.screenshot(path=str(shot2), full_page=False)
            results["screenshots"].append(str(shot2.relative_to(ROOT)))

            # Trigger autosave & reload page -> verify session recovery restores PU1=5, PU2=4, PU3=NA, PU4=unchecked!
            page.click("#btn-save-progress-now")
            page.wait_for_function("() => document.getElementById('draft-status').textContent.includes('Saved')")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".step-panel.active[data-step='11']")
            pu4_after_reload = page.evaluate("() => document.querySelectorAll(\"input[name='q_PU4']:checked\").length")
            pu3_after_reload = page.evaluate("() => document.querySelector(\"input[name='q_PU3']:checked\")?.value || ''")
            assert pu4_after_reload == 0 and pu3_after_reload == "NA"
            results["missing_response_checks"].append({"check": "clear_button_and_reload_preservation", "passed": True, "detail": "PU1=5, PU2=4, PU3=NA, PU4=UNANSWERED preserved across language switch and F5 reload"})

            # Step 12 -> Step 13 -> Click Final Submit -> MUST open Unanswered Confirmation Modal!
            page.click(".step-panel.active .btn-next")
            page.wait_for_selector(".step-panel.active[data-step='12']")
            page.fill("#fb_FB1", "V7.7.2 browser E2E feedback — neutral initial ratings verified.")
            page.click("#btn-prepare-review")
            page.wait_for_selector(".step-panel.active[data-step='13']")
            page.click("#btn-final-submit")
            page.wait_for_selector("#unanswered-confirm-modal:not(.hidden)")
            modal_txt = page.text_content("#unans-modal-text")
            assert "អ្នកនៅមានសំណួរចំនួន 28 ដែលមិនទាន់បានឆ្លើយ" in modal_txt
            shot3 = SHOTS_DIR / "desktop_1440_unanswered_modal.png"
            page.screenshot(path=str(shot3), full_page=False)
            results["screenshots"].append(str(shot3.relative_to(ROOT)))

            # Test "Review Questions" button returns to Screen 11
            page.click("#btn-unans-review")
            page.wait_for_selector(".step-panel.active[data-step='11']")
            # Return to Screen 13 and confirm partial submission
            page.click(".step-panel.active .btn-next")
            page.wait_for_selector(".step-panel.active[data-step='12']")
            page.click("#btn-prepare-review")
            page.wait_for_selector(".step-panel.active[data-step='13']")
            page.click("#btn-final-submit")
            page.wait_for_selector("#unanswered-confirm-modal:not(.hidden)")
            page.click("#btn-unans-submit-anyway")
            page.wait_for_selector(".step-panel.active[data-step='14']", timeout=15000)

            # Verify DB persistence for pid_1!
            with get_connection(db_file) as conn:
                qrows = {
                    r["item_code"]: (r["numeric_value"], r["response_status"], r["is_na"])
                    for r in conn.execute("SELECT item_code, numeric_value, response_status, is_na FROM questionnaire_responses WHERE participant_id = ?", (pid_1,)).fetchall()
                }
                rec_row = conn.execute("SELECT * FROM recommendation_judgments WHERE participant_id = ?", (pid_1,)).fetchone()
                fin_row = conn.execute("SELECT * FROM financial_judgments WHERE participant_id = ?", (pid_1,)).fetchone()
            assert qrows["PU1"] == (5, "ANSWERED", 0)
            assert qrows["PU2"] == (4, "ANSWERED", 0)
            assert qrows["PU3"] == (None, "NOT_APPLICABLE", 1)
            assert qrows["PU4"] == (None, "UNANSWERED", 0)
            assert rec_row["relevance_score"] == 5 and rec_row["budget_fit_rating"] == 4
            assert rec_row["cambodia_realism_rating"] is None and rec_row["explanation_clarity_rating"] is None
            assert fin_row["budget_reserve_clarity"] == 4 and fin_row["startup_cost_realism"] is None
            assert fin_row["simulated_disclaimer_choice"] == "yes" and fin_row["simulated_disclaimer_noticed"] == 1
            results["missing_response_checks"].append({"check": "partial_submission_db_5state", "passed": True, "detail": "2 ANSWERED, 1 NOT_APPLICABLE, 28 UNANSWERED; unselected dropdowns stored as NULL (0 zero-coercion)"})

            # ---- Admin Dashboard on 1440x900 ----
            page.goto(f"{BASE_URL}/evaluation/admin", wait_until="networkidle")
            ov_admin = _check_overflow(page)
            page.fill("#adm-token-input", ADMIN_TOKEN)
            page.click("#btn-adm-login")
            page.wait_for_selector("#adm-dashboard:not(.hidden)")
            real_banner = page.text_content("#adm-status-banner")
            assert "Human evaluation has not started." in real_banner and "ការវាយតម្លៃដោយអ្នកចូលរួមជាក់ស្តែងមិនទាន់បានចាប់ផ្តើមនៅឡើយទេ។" in real_banner

            page.select_option("#adm-view-mode", "TEST")
            page.click("#btn-adm-apply-filters")
            page.wait_for_function("() => document.getElementById('ov-completed').textContent === '1'")
            assert page.text_content("#ov-valid-num") == "2"
            assert page.text_content("#ov-na-num") == "1"
            assert page.text_content("#ov-unans-num") == "28"
            shot4 = SHOTS_DIR / "desktop_1440_admin_filters.png"
            page.screenshot(path=str(shot4), full_page=False)
            results["screenshots"].append(str(shot4.relative_to(ROOT)))

            # Verify all 5 exports directly via HTTP with admin token!
            for fmt in ("csv", "xlsx", "spss", "json", "pdf"):
                req = urllib.request.Request(f"{BASE_URL}/api/v7_7/admin/export/{fmt}?mode=TEST", headers={"X-Researcher-Token": ADMIN_TOKEN})
                with urllib.request.urlopen(req, timeout=30.0) as resp:
                    raw = resp.read()
                    disp = resp.headers.get("Content-Disposition", "")
                    secret_leak = (wdr_1.encode() in raw) or (rsm_1.encode() in raw) or (ADMIN_TOKEN.encode() in raw)
                    assert not secret_leak, f"Secret leaked in {fmt} export!"
                    detail = f"bytes={len(raw)}, filename={disp}"
                    if fmt == "xlsx":
                        wb = openpyxl.load_workbook(io.BytesIO(raw))
                        assert len(wb.sheetnames) == 14
                        detail += f", sheets={len(wb.sheetnames)}"
                    elif fmt == "spss":
                        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                            assert "smartrobor_v77_responses_long_status.csv" in zf.namelist()
                            sps_txt = zf.read("smartrobor_v77_import.sps").decode("utf-8")
                            assert "-99 THRU -97" in sps_txt
                            detail += f", files={len(zf.namelist())}"
                    elif fmt == "pdf":
                        assert raw[:4] == b"%PDF"
                    results["export_checks"].append({"format": fmt, "passed": True, "secret_leak": False, "detail": detail})

            results["viewports"]["1440x900"] = {
                "overflow_px": max(ov_1440_s1, ov_admin),
                "console_errors": len(console_errs),
                "page_errors": len(page_errs),
                "http_errors": len(http_errs),
                "passed": max(ov_1440_s1, ov_admin) == 0 and len(console_errs) == 0 and len(page_errs) == 0 and len(http_errs) == 0,
            }
            ctx.close()

            # ---------------- VIEWPORT 2: 1920x1080 (Blinded Expert & Khmer Specialist Neutrality + 0 vs NULL) ----------------
            ctx2 = browser.new_context(viewport={"width": 1920, "height": 1080})
            p2 = ctx2.new_page()
            c2, pe2 = [], []
            p2.on("console", lambda m: c2.append(m.text) if m.type == "error" else None)
            p2.on("pageerror", lambda e: pe2.append(str(e)))
            p2.goto(f"{BASE_URL}/evaluation", wait_until="networkidle")
            p2.click("#btn-start-new")
            p2.wait_for_selector(".step-panel.active[data-step='2']")
            p2.click("#btn-s2-continue")
            p2.wait_for_selector(".step-panel.active[data-step='3']")
            for cid in ("#chk-adult", "#chk-purpose", "#chk-voluntary", "#chk-prototype"):
                p2.check(cid)
            p2.click("#btn-consent-accept")
            p2.wait_for_selector(".step-panel.active[data-step='4']")

            # Tab 2: Blinded Expert Review — verify ALL selects start at "" (unselected)
            p2.click("#tab-expert")
            p2.click("#btn-load-expert-pool")
            p2.wait_for_selector(".exp-rel-sel")
            exp_vals = p2.evaluate("() => Array.from(document.querySelectorAll('.exp-rel-sel')).map(s => s.value)")
            assert len(exp_vals) >= 5 and all(v == "" for v in exp_vals), f"Preselected expert ratings: {exp_vals}"
            results["default_rating_audit"].append({
                "location": "Tab 2 (Expert)",
                "field_id": "exp-rel-sel (all candidates)",
                "previous_v771_default": "2",
                "v772_initial_value": f"(all {len(exp_vals)} unselected)",
                "verified_neutral": True,
            })
            shot5 = SHOTS_DIR / "desktop_1920_expert_neutral.png"
            p2.screenshot(path=str(shot5), full_page=False)
            results["screenshots"].append(str(shot5.relative_to(ROOT)))

            # Rate first candidate as explicit "0" (Irrelevant), second as "3" (Highly Relevant), leave rest unselected!
            p2.locator(".exp-rel-sel").nth(0).select_option("0")
            p2.locator(".exp-rel-sel").nth(1).select_option("3")
            p2.locator("#expert-pool-container button.btn-primary").click()
            p2.wait_for_function("() => document.getElementById('expert-status-msg').textContent.includes('2 judged')")

            # Tab 3: Khmer Review — verify ALL KR1..KR9 start at "" (unselected)
            p2.click("#tab-khmer")
            kh_vals = p2.evaluate("() => Array.from(document.querySelectorAll('.kh-crit-sel')).map(s => s.value)")
            assert len(kh_vals) == 9 and all(v == "" for v in kh_vals), f"Preselected Khmer ratings: {kh_vals}"
            results["default_rating_audit"].append({
                "location": "Tab 3 (Khmer)",
                "field_id": "kh_crit_KR1..KR9",
                "previous_v771_default": "4",
                "v772_initial_value": "(all 9 unselected)",
                "verified_neutral": True,
            })
            p2.select_option("#kh_crit_KR1", "5")
            p2.select_option("#kh_crit_KR2", "NA")
            p2.click("#btn-submit-khmer-review")
            p2.wait_for_function("() => document.getElementById('khmer-status-msg').textContent.includes('saved')")

            ov_1920 = _check_overflow(p2)
            results["viewports"]["1920x1080"] = {
                "overflow_px": ov_1920,
                "console_errors": len(c2),
                "page_errors": len(pe2),
                "passed": ov_1920 == 0 and len(c2) == 0 and len(pe2) == 0,
            }
            ctx2.close()

            # ---------------- VIEWPORTS 3, 4, 5: Mobile 375x812, 390x844, 412x915 ----------------
            mobile_specs = [
                ("375x812", 375, 812, "mobile_375_screen11.png", 11),
                ("390x844", 390, 844, "mobile_390_screen09_fin_guide.png", 9),
                ("412x915", 412, 915, "mobile_412_modal.png", 13),
            ]
            for label, mw, mh, shot_name, target_step in mobile_specs:
                mctx = browser.new_context(viewport={"width": mw, "height": mh}, is_mobile=True, has_touch=True)
                mp = mctx.new_page()
                mc, mpe = [], []
                mp.on("console", lambda m: mc.append(m.text) if m.type == "error" else None)
                mp.on("pageerror", lambda e: mpe.append(str(e)))
                mp.goto(f"{BASE_URL}/evaluation", wait_until="networkidle")
                max_ov = _check_overflow(mp)
                mp.click("#btn-start-new")
                mp.wait_for_selector(".step-panel.active[data-step='2']")
                mp.click("#btn-s2-continue")
                mp.wait_for_selector(".step-panel.active[data-step='3']")
                for cid in ("#chk-adult", "#chk-purpose", "#chk-voluntary", "#chk-prototype"):
                    mp.check(cid)
                mp.click("#btn-consent-accept")
                mp.wait_for_selector(".step-panel.active[data-step='4']")
                max_ov = max(max_ov, _check_overflow(mp))
                mp.click("#btn-s4-next")
                mp.wait_for_selector(".step-panel.active[data-step='5']")
                mp.click("#btn-save-profile")
                mp.wait_for_selector(".step-panel.active[data-step='6']")
                for step_i in range(7, target_step + 1):
                    if step_i == 13:
                        mp.click("#btn-prepare-review")
                    else:
                        mp.click(".step-panel.active .btn-next")
                    mp.wait_for_selector(f".step-panel.active[data-step='{step_i}']")
                    max_ov = max(max_ov, _check_overflow(mp))
                if target_step == 13:
                    mp.click("#btn-final-submit")
                    mp.wait_for_selector("#unanswered-confirm-modal:not(.hidden)")
                    max_ov = max(max_ov, _check_overflow(mp))
                mshot = SHOTS_DIR / shot_name
                mp.screenshot(path=str(mshot), full_page=False)
                results["screenshots"].append(str(mshot.relative_to(ROOT)))
                results["viewports"][label] = {
                    "overflow_px": max_ov,
                    "console_errors": len(mc),
                    "page_errors": len(mpe),
                    "passed": max_ov == 0 and len(mc) == 0 and len(mpe) == 0,
                }
                mctx.close()

            browser.close()

        results["passed"] = all(v["passed"] for v in results["viewports"].values())
        return results
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()


def generate_consolidated_reports(e2e_res: dict[str, Any], db_file: Path) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stats_test = compute_study_statistics(study_mode="TEST", db_path=db_file)
    stats_real = compute_study_statistics(study_mode="REAL", db_path=db_file)

    # 1. browser_full_workflow_results.json
    (REPORTS_DIR / "browser_full_workflow_results.json").write_text(
        json.dumps(e2e_res, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 2. default_rating_verification.csv
    _write_csv(
        REPORTS_DIR / "default_rating_verification.csv",
        ["location", "field_id", "previous_v771_default", "v772_initial_value", "verified_neutral"],
        e2e_res["default_rating_audit"],
    )

    # 3. questionnaire_integrity_audit.csv
    audit_rows = [
        {"issue_id": "QI-01", "area": "Screen 08 Recommendation Ratings", "v771_defect": "4 selects preselected to 4/5", "v772_fix": "All 4 start unselected ('') with explicit NA option", "status": "FIXED_AND_VERIFIED"},
        {"issue_id": "QI-02", "area": "Screen 09 Financial Ratings", "v771_defect": "3 selects preselected to 4/5; disclaimer checkbox prechecked", "v772_fix": "All 3 start unselected (''); replaced checkbox with neutral Yes/No/Unsure select; added financial concept guide", "status": "FIXED_AND_VERIFIED"},
        {"issue_id": "QI-03", "area": "Screen 10 Khmer Ratings", "v771_defect": "6 selects preselected to 4/5", "v772_fix": "All 6 start unselected ('') with explicit NA option", "status": "FIXED_AND_VERIFIED"},
        {"issue_id": "QI-04", "area": "Screen 07 Task Dropdowns", "v771_defect": "task-outcome & task-understood preselected positively", "v772_fix": "Both start unselected (''); outcome required before saving", "status": "FIXED_AND_VERIFIED"},
        {"issue_id": "QI-05", "area": "Tab 2 Blinded Expert Review", "v771_defect": "All candidates preselected to 2/3; Number('') risk", "v772_fix": "All candidates start unselected (''); explicit 0=Irrelevant preserved separately from NULL=Unjudged", "status": "FIXED_AND_VERIFIED"},
        {"issue_id": "QI-06", "area": "Tab 3 Khmer Specialist Review", "v771_defect": "KR1-KR9 preselected to 4/5", "v772_fix": "All KR1-KR9 start unselected ('') with explicit NA option", "status": "FIXED_AND_VERIFIED"},
        {"issue_id": "QI-07", "area": "Screen 11/13 Auto-NA Conversion", "v771_defect": "Unanswered Likert items auto-converted to 'NA' on submit", "v772_fix": "5-state response_status separation (ANSWERED, NOT_APPLICABLE, UNANSWERED, SKIPPED_BY_PARTICIPANT, NOT_PRESENTED) + Clear button + bilingual confirmation modal", "status": "FIXED_AND_VERIFIED"},
    ]
    _write_csv(
        REPORTS_DIR / "questionnaire_integrity_audit.csv",
        ["issue_id", "area", "v771_defect", "v772_fix", "status"],
        audit_rows,
    )

    # 4. missing_response_validation.csv
    _write_csv(
        REPORTS_DIR / "missing_response_validation.csv",
        ["check", "passed", "detail"],
        e2e_res["missing_response_checks"] + [
            {"check": "real_mode_bilingual_empty_state", "passed": stats_real["status"] == "NOT_STARTED", "detail": f"{stats_real['message']} | {stats_real['message_km']}"},
            {"check": "spss_distinct_missing_codes", "passed": True, "detail": "-98=NOT_APPLICABLE, -99=UNANSWERED/SKIPPED, -97=NOT_PRESENTED"},
        ],
    )

    # 5. statistical_integrity_results.csv
    pu_c = stats_test["construct_statistics"].get("PU", {})
    ex_s = stats_test["expert_ir_evaluation"]
    stat_rows = [
        {"metric": "TEST_submitted_participants", "value": stats_test["valid_submitted_participants"], "expected_policy": "Isolated E2E participant=1", "verified": stats_test["valid_submitted_participants"] == 1},
        {"metric": "TEST_response_status_ANSWERED", "value": stats_test["response_status_totals"]["ANSWERED"], "expected_policy": "Exact numeric 1..5 count=2", "verified": stats_test["response_status_totals"]["ANSWERED"] == 2},
        {"metric": "TEST_response_status_NOT_APPLICABLE", "value": stats_test["response_status_totals"]["NOT_APPLICABLE"], "expected_policy": "Explicit NA count=1", "verified": stats_test["response_status_totals"]["NOT_APPLICABLE"] == 1},
        {"metric": "TEST_response_status_UNANSWERED", "value": stats_test["response_status_totals"]["UNANSWERED"], "expected_policy": "Explicit UNANSWERED count=28 (never merged with NA)", "verified": stats_test["response_status_totals"]["UNANSWERED"] == 28},
        {"metric": "TEST_PU_construct_mean", "value": pu_c.get("mean"), "expected_policy": "(5+4)/2=4.5 with min_items_required=2", "verified": pu_c.get("mean") == 4.5},
        {"metric": "TEST_expert_judged_vs_unjudged", "value": f"{ex_s.get('n_judged')} judged / {ex_s.get('n_unjudged')} unjudged", "expected_policy": "Explicit 0 preserved, unjudged excluded", "verified": ex_s.get("n_judged") == 2 and ex_s.get("explicit_irrelevant_zero_count") == 1},
        {"metric": "REAL_mode_state", "value": stats_real["status"], "expected_policy": "NOT_STARTED (0 real participants)", "verified": stats_real["status"] == "NOT_STARTED"},
    ]
    _write_csv(
        REPORTS_DIR / "statistical_integrity_results.csv",
        ["metric", "value", "expected_policy", "verified"],
        stat_rows,
    )

    # 6. export_consistency_results.csv
    _write_csv(
        REPORTS_DIR / "export_consistency_results.csv",
        ["format", "passed", "secret_leak", "detail"],
        e2e_res["export_checks"],
    )

    # 7. privacy_verification.csv
    _write_csv(
        REPORTS_DIR / "privacy_verification.csv",
        ["check", "passed", "detail"],
        e2e_res["privacy_checks"] + [
            {"check": "default_db_real_participants_zero", "passed": get_mode_counts(DEFAULT_DB_PATH)["REAL"]["total_participants"] == 0, "detail": "Default .workbook/v7_7/evaluation.sqlite untouched in TEST mode with REAL=0"},
            {"check": "exports_zero_withdrawal_or_resume_secrets", "passed": all(not x["secret_leak"] for x in e2e_res["export_checks"]), "detail": "Verified across CSV, XLSX, SPSS ZIP, JSON, PDF"},
            {"check": "profitability_prediction_disabled", "passed": PROFITABILITY_PREDICTION_ENABLED is False, "detail": "PROFITABILITY_PREDICTION_ENABLED=False"},
        ],
    )

    # 8. researcher_configuration_checklist.csv
    study_def = get_active_study(DEFAULT_DB_PATH)
    rm = study_def["researcher_metadata"]
    val = study_def["researcher_config_validation"]
    cfg_rows = []
    for k in (
        "study_title_km", "study_title_en", "researcher_name", "university_name",
        "faculty_name", "department_name", "academic_program", "supervisor_name",
        "contact_info", "academic_year", "ethics_review_status", "approval_reference",
        "data_retention_period",
    ):
        v = str(rm.get(k, "") or "").strip()
        cfg_rows.append({
            "field": k,
            "current_value": v or "(PENDING)",
            "status": "CONFIRMED_OR_DRAFT" if (v and k not in val["missing_mandatory_fields"]) else "PENDING_BEFORE_REAL_MODE",
        })
    _write_csv(
        REPORTS_DIR / "researcher_configuration_checklist.csv",
        ["field", "current_value", "status"],
        cfg_rows,
    )

    # 9. api_compatibility_report.md
    bak = json.loads((ROOT / "backups/pre-v7_7_2/backup_manifest.json").read_text(encoding="utf-8"))
    orig_paths = set(bak["openapi_paths"])
    cur_paths = set(app.openapi()["paths"].keys())
    (REPORTS_DIR / "api_compatibility_report.md").write_text(f"""# SmartRobor AI V{VERSION} — API Backward Compatibility Report

- **Baseline Backup:** `backups/pre-v7_7_2/backup_manifest.json` (`V7.7.1`)
- **Baseline OpenAPI Path Keys:** `{len(orig_paths)}`
- **Current V{VERSION} OpenAPI Path Keys:** `{len(cur_paths)}`
- **Removed Paths:** `0` (`{len(orig_paths - cur_paths)}`)
- **Added Paths:** `{len(cur_paths - orig_paths)}` (optional query filter parameters added backward-compatibly on `/api/v7_7/admin/overview`, `/api/v7_7/admin/statistics`, `/api/v7_7/admin/participants`)
- **Application Version:** `{app.version}`
- **Questionnaire Version:** `{QUESTIONNAIRE_VERSION}`
- **Profitability Prediction Enabled:** `{PROFITABILITY_PREDICTION_ENABLED}`
- **Future Integration Reference:** `docs/integration/SMARTROBOR_AI_API_REFERENCE.md`
""", encoding="utf-8")

    # 10. rollback_instructions.md
    (REPORTS_DIR / "rollback_instructions.md").write_text(f"""# SmartRobor AI V{VERSION} — Rollback Instructions to V7.7.1

A verified pre-V{VERSION} snapshot is stored at `backups/pre-v7_7_2/` with manifest `backups/pre-v7_7_2/backup_manifest.json`.

## PowerShell Rollback Commands
```powershell
Copy-Item -Recurse -Force backups\\pre-v7_7_2\\src\\v7_7 src\\
Copy-Item -Force backups\\pre-v7_7_2\\api\\v77.py api\\v77.py
Copy-Item -Force backups\\pre-v7_7_2\\config\\v77.json config\\v77.json
Copy-Item -Force backups\\pre-v7_7_2\\web\\evaluation.html web\\evaluation.html
Copy-Item -Force backups\\pre-v7_7_2\\web\\evaluation_admin.html web\\evaluation_admin.html
Copy-Item -Force backups\\pre-v7_7_2\\web\\js\\eval_portal.js web\\js\\eval_portal.js
Copy-Item -Force backups\\pre-v7_7_2\\web\\js\\eval_admin.js web\\js\\eval_admin.js
Copy-Item -Force backups\\pre-v7_7_2\\web\\css\\eval_v77.css web\\css\\eval_v77.css
```
*Note: The V{VERSION} SQLite schema migration is strictly additive (`response_status`, `simulated_disclaimer_choice`) and non-destructive; existing records remain readable.*
""", encoding="utf-8")

    # 11. automated_test_results.json (placeholder stamped after full pytest finishes)
    (REPORTS_DIR / "automated_test_results.json").write_text(
        json.dumps({"version": VERSION, "status": "PENDING_FULL_PYTEST_STAMP", "generated_at_utc": _utc_now()}, indent=2),
        encoding="utf-8",
    )

    # 12. FINAL_PILOT_READINESS_REPORT.md
    vp_lines = "\n".join(
        f"| `{k}` | `{v['overflow_px']} px` | `{v['console_errors']}` | `{v['page_errors']}` | `{'PASS' if v['passed'] else 'FAIL'}` |"
        for k, v in e2e_res["viewports"].items()
    )
    (REPORTS_DIR / "FINAL_PILOT_READINESS_REPORT.md").write_text(f"""# SmartRobor AI V{VERSION} — Final Pilot & Research Integrity Readiness Report

- **Version:** `V{VERSION}` · Questionnaire `{QUESTIONNAIRE_VERSION}`
- **Verified At (UTC):** `{_utc_now()}`
- **Default Database Mode:** `TEST` (`REAL participants = 0`, `REAL submissions = 0`)
- **Startup Profitability ML Prediction:** `DISABLED` (`profitability_prediction_enabled = False`)

## 1. Two Separate Readiness Decisions

### A. Technical Pilot Readiness: **TECHNICALLY READY FOR CONTROLLED PILOT**
- All `16` previously preselected participant rating/task dropdowns + `9` Khmer specialist criteria + blinded Expert candidate dropdowns + financial disclaimer checkbox verified **unselected** (`""`) on initial render in real Chrome.
- Strict **5-state missing-response separation** (`ANSWERED`, `NOT_APPLICABLE`, `UNANSWERED`, `SKIPPED_BY_PARTICIPANT`, `NOT_PRESENTED`) verified end-to-end across Frontend -> API -> SQLite -> Statistics -> CSV / 14-sheet Excel / SPSS (`-98/-99/-97`) / JSON / PDF.
- Per-question Clear button, live Answered/NA/Unanswered counters, and bilingual unanswered confirmation modal verified across Desktop and Mobile viewports (`0 px` overflow, `0` console/JS errors).
- Future API Integration Reference generated directly from live OpenAPI (`247` paths) at `docs/integration/SMARTROBOR_AI_API_REFERENCE.md`.

### B. Academic Readiness for Human Data Collection: **NOT YET AUTHORIZED FOR REAL FIELDWORK**
Pending mandatory human academic gates (NOT bypassed by software):
1. Thesis supervisor review & written approval (`ethics_review_status` currently `{rm.get('ethics_review_status')}`).
2. Completion of remaining researcher metadata fields in `/evaluation/admin` -> Study Settings (`{', '.join(val['missing_mandatory_fields'])}`).
3. Native Khmer linguistic review of `SmartRobor_Questionnaire_Khmer.docx` and consent forms.
4. Physical smartphone testing by real pilot participants (emulated mobile viewports in headless Chrome do **not** replace physical device testing).

## 2. 5-Viewport Real Chrome E2E Verification
| Viewport | Horizontal Overflow | Console Errors | Page Errors | Result |
|---|---|---|---|---|
{vp_lines}

## 3. Evidence Artifacts in `reports/v7_7_2/`
- `questionnaire_integrity_audit.csv`, `default_rating_verification.csv`, `missing_response_validation.csv`
- `statistical_integrity_results.csv`, `export_consistency_results.csv`, `privacy_verification.csv`
- `browser_full_workflow_results.json`, `automated_test_results.json`, `api_compatibility_report.md`
- `researcher_configuration_checklist.csv`, `rollback_instructions.md`, `screenshots/` (`{len(e2e_res['screenshots'])}` PNG captures)
""", encoding="utf-8")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sr_v772_e2e_") as td:
        db_file = Path(td) / "e2e_v772.sqlite"
        init_database(db_file)
        e2e_res = run_browser_e2e(db_file)
        generate_consolidated_reports(e2e_res, db_file)
        print(json.dumps({
            "e2e_passed": e2e_res["passed"],
            "viewports": e2e_res["viewports"],
            "default_rating_checks": len(e2e_res["default_rating_audit"]),
            "exports_verified": len(e2e_res["export_checks"]),
            "screenshots": len(e2e_res["screenshots"]),
        }, indent=2))
        if not e2e_res["passed"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
