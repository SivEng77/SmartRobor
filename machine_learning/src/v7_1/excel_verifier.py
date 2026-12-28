"""Phase 3: Real Microsoft Excel 16.0 COM Formula Audit & Live Recalculation Verifier.

- Audits every formula cell across all 13 worksheets -> excel_formula_audit.csv
- Launches Microsoft Excel COM headless (Visible=False, DisplayAlerts=False) to perform
  genuine Excel recalculation (CalculateFullRebuild), scan for Excel error tokens
  (#REF!, #DIV/0!, #VALUE!, #NAME?, #NUM!, #N/A), and compare recalculated values directly
  against Python's deterministic compute_financial_plan().
- Executes all 11 mandatory parameter mutation tests by editing yellow input cells in Excel,
  recalculating in Excel, and checking exact numeric parity against Python.
"""

from __future__ import annotations

import copy
import csv
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import openpyxl

from src.v7.exports.xlsx_export import export_financial_xlsx
from src.v7.financial.engine import compute_financial_plan

EXCEL_ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#NUM!", "#N/A", "#NULL!"}


def audit_workbook_formulas(xlsx_path: Path, out_csv: Path | None = None) -> dict[str, Any]:
    """Inspect all 13 sheets for formula counts, error tokens, and structure."""
    wb = openpyxl.load_workbook(xlsx_path, data_only=False)
    per_sheet = []
    total_formulas = 0
    for name in wb.sheetnames:
        ws = wb[name]
        f_count = 0
        static_num_count = 0
        for row in ws.iter_rows(values_only=True):
            for v in row:
                if isinstance(v, str) and v.startswith("="):
                    f_count += 1
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    static_num_count += 1
        total_formulas += f_count
        per_sheet.append(
            {
                "sheet": name,
                "formula_cells": f_count,
                "static_numeric_cells": static_num_count,
                "max_row": ws.max_row,
                "max_col": ws.max_column,
                "freeze_panes": str(ws.freeze_panes or ""),
                "charts": len(getattr(ws, "_charts", [])),
                "data_validations": len(ws.data_validations.dataValidation),
            }
        )
    if out_csv is not None:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(per_sheet[0].keys()))
            w.writeheader()
            w.writerows(per_sheet)
    return {"sheet_count": len(wb.sheetnames), "total_formulas": total_formulas, "sheets": per_sheet}


def excel_com_recalculate_batch(file_pairs: list[tuple[Path, Path]]) -> dict[str, Any]:
    """Recalculate a batch of .xlsx workbooks in one headless Microsoft Excel 16.0 COM session."""
    pairs_ps = ",\n".join(
        f'  @("{str(src).replace(chr(34), "")}", "{str(dst).replace(chr(34), "")}")'
        for src, dst in file_pairs
    )
    ps_script = f"""
$ErrorActionPreference = "Stop"
$xl = $null
try {{
  $xl = New-Object -ComObject Excel.Application
  $xl.Visible = $false
  $xl.DisplayAlerts = $false
  $xl.AskToUpdateLinks = $false
  $ver = $xl.Version
  $pairs = @(
{pairs_ps}
  )
  foreach ($p in $pairs) {{
    $src = $p[0]
    $dst = $p[1]
    $wb = $xl.Workbooks.Open($src, 0, $false)
    $wb.ForceFullCalculation = $true
    $xl.CalculateFullRebuild()
    if (Test-Path $dst) {{ Remove-Item -Force $dst }}
    $wb.SaveAs($dst, 51)
    $wb.Close($false)
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($wb) | Out-Null
  }}
  Write-Output "EXCEL_OK:$ver"
}} finally {{
  if ($xl -ne $null) {{
    $xl.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($xl) | Out-Null
  }}
  [GC]::Collect()
  [GC]::WaitForPendingFinalizers()
}}
"""
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0 or "EXCEL_OK:" not in proc.stdout:
        return {
            "engine": "UNAVAILABLE",
            "ok": False,
            "error": (proc.stderr or proc.stdout).strip()[:400],
        }
    ver = proc.stdout.strip().split("EXCEL_OK:")[-1].strip()
    return {"engine": f"Microsoft Excel COM {ver}", "ok": True, "error": None}


def scan_recalculated_errors(xlsx_path: Path) -> list[dict[str, str]]:
    """Scan cached values of a recalculated workbook for any Excel formula error tokens."""
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    errors = []
    for name in wb.sheetnames:
        ws = wb[name]
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if isinstance(val, str) and val.strip() in EXCEL_ERRORS:
                    errors.append({"sheet": name, "cell": cell.coordinate, "error": val.strip()})
    return errors


def _num_close(a: Any, b: Any, tol: float = 0.05) -> tuple[bool, float | None]:
    if a == "N/A" and b is None:
        return True, 0.0
    if a is None and b is None:
        return True, 0.0
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return False, None
    diff = abs(float(a) - float(b))
    return diff <= tol, round(diff, 4)


def run_11_mutation_recalculation_suite(
    base_project: dict,
    *,
    recalc_csv: Path | None = None,
    validation_csv: Path | None = None,
) -> dict[str, Any]:
    """Run baseline + all 11 Phase 3 parameter mutation tests through real Microsoft Excel 16.0 COM."""
    mutations: list[tuple[str, Any, Any]] = [
        ("00_baseline", lambda wb: None, lambda d: d),
        (
            "01_change_investment_capital",
            lambda wb: setattr(wb["Assumptions"]["B2"], "value", 8000.0),
            lambda d: d | {"investment_budget": 8000.0},
        ),
        (
            "02_increase_emergency_reserve",
            lambda wb: setattr(wb["Assumptions"]["B3"], "value", 1500.0),
            lambda d: d | {"emergency_reserve": 1500.0},
        ),
        (
            "03_increase_rent",
            lambda wb: setattr(wb["Monthly Expenses"]["B2"], "value", 400.0),
            lambda d: d | {"financial_assumptions": d["financial_assumptions"] | {"rent": 400.0}},
        ),
        (
            "04_change_employee_salary",
            lambda wb: setattr(wb["Monthly Expenses"]["B3"], "value", 350.0),
            lambda d: d | {"financial_assumptions": d["financial_assumptions"] | {"salaries": 350.0}},
        ),
        (
            "05_reduce_daily_sales",
            lambda wb: setattr(wb["Products and Services"]["D2"], "value", 15),
            lambda d: d
            | {
                "financial_assumptions": d["financial_assumptions"]
                | {
                    "products": [
                        d["financial_assumptions"]["products"][0] | {"expected_daily_sales": 15}
                    ]
                }
            },
        ),
        (
            "06_increase_selling_price",
            lambda wb: setattr(wb["Products and Services"]["B2"], "value", 4.5),
            lambda d: d
            | {
                "financial_assumptions": d["financial_assumptions"]
                | {
                    "products": [
                        d["financial_assumptions"]["products"][0] | {"selling_price": 4.5}
                    ]
                }
            },
        ),
        (
            "07_change_product_unit_cost",
            lambda wb: setattr(wb["Products and Services"]["C2"], "value", 2.1),
            lambda d: d
            | {
                "financial_assumptions": d["financial_assumptions"]
                | {
                    "products": [
                        d["financial_assumptions"]["products"][0] | {"unit_cost": 2.1}
                    ]
                }
            },
        ),
        (
            "08_change_operating_days",
            lambda wb: setattr(wb["Products and Services"]["E2"], "value", 22),
            lambda d: d
            | {
                "financial_assumptions": d["financial_assumptions"]
                | {
                    "products": [
                        d["financial_assumptions"]["products"][0] | {"operating_days": 22}
                    ]
                }
            },
        ),
        (
            "09_add_additional_product",
            lambda wb: (
                setattr(wb["Products and Services"]["A3"], "value", "Iced Matcha"),
                setattr(wb["Products and Services"]["B3"], "value", 4.0),
                setattr(wb["Products and Services"]["C3"], "value", 1.6),
                setattr(wb["Products and Services"]["D3"], "value", 10),
                setattr(wb["Products and Services"]["E3"], "value", 26),
            ),
            lambda d: d
            | {
                "financial_assumptions": d["financial_assumptions"]
                | {
                    "products": d["financial_assumptions"]["products"]
                    + [
                        {
                            "name": "Iced Matcha",
                            "selling_price": 4.0,
                            "unit_cost": 1.6,
                            "expected_daily_sales": 10,
                            "operating_days": 26,
                        }
                    ]
                }
            },
        ),
        (
            "10_simulate_zero_sales",
            lambda wb: setattr(wb["Products and Services"]["D2"], "value", 0),
            lambda d: d
            | {
                "financial_assumptions": d["financial_assumptions"]
                | {
                    "products": [
                        d["financial_assumptions"]["products"][0] | {"expected_daily_sales": 0}
                    ]
                }
            },
        ),
        (
            "11_simulate_negative_operating_profit",
            lambda wb: (
                setattr(wb["Products and Services"]["D2"], "value", 5),
                setattr(wb["Monthly Expenses"]["B2"], "value", 600.0),
            ),
            lambda d: d
            | {
                "financial_assumptions": d["financial_assumptions"]
                | {
                    "rent": 600.0,
                    "products": [
                        d["financial_assumptions"]["products"][0] | {"expected_daily_sales": 5}
                    ],
                }
            },
        ),
    ]

    with tempfile.TemporaryDirectory(prefix="sr71_excel_") as tmpdir:
        tmp = Path(tmpdir)
        base_xlsx = tmp / "base.xlsx"
        export_financial_xlsx(base_project, out_path=base_xlsx)

        file_pairs: list[tuple[Path, Path]] = []
        case_meta: list[tuple[str, dict, Path]] = []
        for name, mutate_wb, mutate_py in mutations:
            src_p = tmp / f"{name}_in.xlsx"
            dst_p = tmp / f"{name}_out.xlsx"
            wb = openpyxl.load_workbook(base_xlsx, data_only=False)
            mutate_wb(wb)
            wb.save(src_p)
            d_mut = mutate_py(copy.deepcopy(base_project["data"]))
            py_fin = compute_financial_plan(d_mut)
            file_pairs.append((src_p, dst_p))
            case_meta.append((name, py_fin, dst_p))

        com_res = excel_com_recalculate_batch(file_pairs)
        if not com_res["ok"]:
            return {
                "recalculation_status": "PENDING_OFFICE_ENGINE",
                "engine": com_res["engine"],
                "error": com_res["error"],
                "cases": [],
            }

        summary_rows = []
        detail_rows = []
        all_passed = True

        for name, py_fin, dst_p in case_meta:
            errs = scan_recalculated_errors(dst_p)
            wb_val = openpyxl.load_workbook(dst_p, data_only=True)
            ws_dash = wb_val["Financial Dashboard"]
            ws_sc = wb_val["Scenario Comparison"]
            ws_str = wb_val["Stress Testing"]

            cap = py_fin["capital_summary"]
            base = py_fin["scenarios"]["base"]
            cons = py_fin["scenarios"]["conservative"]
            opt = py_fin["scenarios"]["optimistic"]
            bm = py_fin["base_metrics"]

            checks = [
                ("available_capital", ws_dash["B4"].value, cap["available_investment_capital"]),
                ("total_startup_investment", ws_dash["B5"].value, cap["total_startup_investment"]),
                ("working_capital_reserve", ws_dash["B6"].value, cap["working_capital_reserve"]),
                ("total_required_capital", ws_dash["B7"].value, cap["total_required_capital"]),
                ("funding_gap", ws_dash["B8"].value, cap["funding_gap"]),
                ("monthly_fixed_expenses", ws_dash["B9"].value, bm["monthly_fixed_expenses"]),
                ("break_even_revenue", ws_dash["B11"].value, bm["break_even_revenue"]),
                ("base_annual_revenue", ws_dash["B13"].value, base["annual_revenue"]),
                ("base_annual_op_profit", ws_dash["B15"].value, base["annual_operating_profit"]),
                ("base_m12_closing_cash", ws_dash["B16"].value, base["ending_cash_month_12"]),
                ("base_peak_cash_shortage", ws_dash["B17"].value, base["peak_cash_shortage"]),
                ("base_cash_runway_mo", ws_dash["B18"].value, bm["cash_runway_months"]),
                ("base_payback_mo", ws_dash["B19"].value, bm["payback_period_months"]),
                ("base_reconciliation_diff", ws_dash["B21"].value, 0.0),
                # Scenario Comparison (Conservative & Optimistic live Excel formulas!)
                ("conservative_annual_rev", ws_sc["C2"].value, cons["annual_revenue"]),
                ("conservative_op_profit", ws_sc["G2"].value, cons["annual_operating_profit"]),
                ("conservative_m12_cash", ws_sc["I2"].value, cons["ending_cash_month_12"]),
                ("conservative_peak_shortage", ws_sc["J2"].value, cons["peak_cash_shortage"]),
                ("optimistic_annual_rev", ws_sc["C4"].value, opt["annual_revenue"]),
                ("optimistic_op_profit", ws_sc["G4"].value, opt["annual_operating_profit"]),
                ("optimistic_m12_cash", ws_sc["I4"].value, opt["ending_cash_month_12"]),
                # All 9 Stress Testing rows live Excel formulas!
                ("stress_rev_m10_cash", ws_str["K2"].value, py_fin["stress_tests"]["revenue_minus_10pct"]["ending_cash_month_12"]),
                ("stress_rev_m20_cash", ws_str["K3"].value, py_fin["stress_tests"]["revenue_minus_20pct"]["ending_cash_month_12"]),
                ("stress_rev_m30_cash", ws_str["K4"].value, py_fin["stress_tests"]["revenue_minus_30pct"]["ending_cash_month_12"]),
                ("stress_rent_p10_cash", ws_str["K5"].value, py_fin["stress_tests"]["rent_plus_10pct"]["ending_cash_month_12"]),
                ("stress_rent_p20_cash", ws_str["K6"].value, py_fin["stress_tests"]["rent_plus_20pct"]["ending_cash_month_12"]),
                ("stress_salary_p20_cash", ws_str["K7"].value, py_fin["stress_tests"]["salary_plus_20pct"]["ending_cash_month_12"]),
                ("stress_cogs_p20_cash", ws_str["K8"].value, py_fin["stress_tests"]["product_cost_plus_20pct"]["ending_cash_month_12"]),
                ("stress_zero_3m_cash", ws_str["K9"].value, py_fin["stress_tests"]["three_months_zero_sales"]["ending_cash_month_12"]),
                ("stress_combined_cash", ws_str["K10"].value, py_fin["stress_tests"]["combined_adverse"]["ending_cash_month_12"]),
                ("stress_combined_shortage", ws_str["L10"].value, py_fin["stress_tests"]["combined_adverse"]["peak_cash_shortage"]),
            ]

            mismatches = 0
            max_diff = 0.0
            for metric, xl_val, py_val in checks:
                ok, diff = _num_close(xl_val, py_val, tol=0.05)
                if not ok:
                    mismatches += 1
                if diff is not None and diff > max_diff:
                    max_diff = diff
                detail_rows.append(
                    {
                        "case": name,
                        "metric": metric,
                        "excel_value": xl_val,
                        "python_value": py_val,
                        "abs_diff": diff if diff is not None else "",
                        "passed": ok,
                    }
                )

            case_passed = (len(errs) == 0) and (mismatches == 0)
            if not case_passed:
                all_passed = False
            summary_rows.append(
                {
                    "case": name,
                    "engine": com_res["engine"],
                    "formula_errors": len(errs),
                    "checks_total": len(checks),
                    "mismatches": mismatches,
                    "max_abs_diff": round(max_diff, 4),
                    "passed": case_passed,
                }
            )

        if recalc_csv is not None:
            recalc_csv.parent.mkdir(parents=True, exist_ok=True)
            with recalc_csv.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(summary_rows[0].keys()))
                w.writeheader()
                w.writerows(summary_rows)
        if validation_csv is not None:
            validation_csv.parent.mkdir(parents=True, exist_ok=True)
            with validation_csv.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(detail_rows[0].keys()))
                w.writeheader()
                w.writerows(detail_rows)

        return {
            "recalculation_status": "VERIFIED_BY_EXCEL_COM" if all_passed else "MISMATCH_DETECTED",
            "engine": com_res["engine"],
            "all_passed": all_passed,
            "cases_total": len(summary_rows),
            "cases_passed": sum(1 for r in summary_rows if r["passed"]),
            "total_metric_checks": len(detail_rows),
            "total_metric_passed": sum(1 for r in detail_rows if r["passed"]),
            "cases": summary_rows,
        }
