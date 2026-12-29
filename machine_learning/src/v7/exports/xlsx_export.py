"""V7.1 13-Worksheet 100% Formula-Driven Excel Financial Workbook Exporter.

Worksheets:
 1. Instructions           (color legend, evidence definitions, non-forecast notice)
 2. Business Profile       (metadata & financial evidence status)
 3. Assumptions            (yellow editable inputs, teal calcs, seasonal & stress params, data validation)
 4. Startup Costs          (live Excel formulas, funding gap warning)
 5. Monthly Expenses       (live Excel formulas)
 6. Products and Services  (15 editable product slots + live formulas so new products auto-cascade)
 7. Revenue                (12-month Base / Conservative / Optimistic revenue & COGS formulas)
 8. Break-even             (live Excel formulas with zero-division / unavailable 'N/A' guards)
 9. Cash Flow              (12-month reconciled formulas + peak shortage, runway, payback, ROI)
10. Scenario Comparison    (100% live Excel formulas for Conservative, Base, Optimistic + M0..M12 cash matrix)
11. Stress Testing         (100% live Excel formulas for all 9 stress scenarios + M0..M12 cash matrix)
12. Supplier Comparison    (20 editable quotation slots with =D*E and =SUM formulas)
13. Financial Dashboard    (live KPI links + 3 titled charts + conditional warning/positive formatting)

Guarantees:
- Zero macros (.xlsx only)
- Zero circular references
- Zero static calculated financial numbers
- Zero misleading zeros for unavailable ROI / Payback / Runway / Break-even (displays "N/A")
- Protects all user-authored text against Excel formula injection (`=`, `+`, `-`, `@`).
"""

from __future__ import annotations

import io
from pathlib import Path

import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from src.v7 import VERSION
from src.v7.validation.schemas import sanitize_spreadsheet_cell

HEADER_FILL = PatternFill("solid", fgColor="0F766E")
SUBHEADER_FILL = PatternFill("solid", fgColor="115E59")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10.5)
INPUT_FILL = PatternFill("solid", fgColor="FEF9C3")  # Light yellow: editable inputs
CALC_FILL = PatternFill("solid", fgColor="CCFBF1")   # Light teal: calculated results
WARN_FILL = PatternFill("solid", fgColor="FEE2E2")   # Soft red: financial warnings
WARN_FONT = Font(color="991B1B", bold=True)
POS_FILL = PatternFill("solid", fgColor="DCFCE7")    # Soft green: positive operating outcomes
POS_FONT = Font(color="166534", bold=True)
BOLD = Font(bold=True)
THIN_SIDE = Side(style="thin", color="CBD5E1")
GRID_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

NUM_FMT = "#,##0.00"
INT_FMT = "#,##0"
PCT_FMT = "0.00%"

PRODUCT_SLOTS = 15   # Rows 2..16; Row 17 is TOTAL STEADY MONTHLY
PRODUCT_TOTAL_ROW = PRODUCT_SLOTS + 2  # Row 17
SUPPLIER_SLOTS = 20  # Rows 2..21; Row 22 is TOTAL QUOTED


def _safe(v):
    return sanitize_spreadsheet_cell(v)


def _style_header(ws, row_idx: int = 1, fill=HEADER_FILL):
    for cell in ws[row_idx]:
        cell.fill = fill
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _apply_print_and_freeze(ws, freeze_cell: str = "A2", landscape: bool = True):
    ws.freeze_panes = freeze_cell
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if landscape else ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


def _add_pos_neg_cf(ws, cell_range: str, warn_below_zero: bool = True):
    if warn_below_zero:
        ws.conditional_formatting.add(
            cell_range,
            CellIsRule(operator="lessThan", formula=["0"], fill=WARN_FILL, font=WARN_FONT),
        )
        ws.conditional_formatting.add(
            cell_range,
            CellIsRule(operator="greaterThan", formula=["0"], fill=POS_FILL, font=POS_FONT),
        )
    else:
        # Used for Funding Gap / Peak Cash Shortage (red when > 0, green when == 0)
        ws.conditional_formatting.add(
            cell_range,
            CellIsRule(operator="greaterThan", formula=["0"], fill=WARN_FILL, font=WARN_FONT),
        )
        ws.conditional_formatting.add(
            cell_range,
            CellIsRule(operator="equal", formula=["0"], fill=POS_FILL, font=POS_FONT),
        )


def export_financial_xlsx(project: dict, out_path: Path | None = None) -> bytes:
    d = project["data"]
    fa = d.get("financial_assumptions") or {}
    fin = project.get("financial") or {}
    sup = project.get("suppliers") or {}
    cur = d.get("currency", "USD")
    premises = d.get("available_premises") or "rent"
    evidence_label = fin.get("evidence_status", "USER_PROVIDED" if fa else "UNAVAILABLE")
    cur_fmt = f'"{cur} "#,##0.00' if cur == "KHR" else '"$"#,##0.00'

    wb = openpyxl.Workbook()

    # ==========================================================================
    # 1. Instructions
    # ==========================================================================
    ws_ins = wb.active
    ws_ins.title = "Instructions"
    ws_ins.append(["SmartRobor AI V7.1 — Interactive Financial Projection Workbook", f"Version {VERSION}"])
    _style_header(ws_ins, 1)
    legend_rows = [
        ("Editable Input Cells (Light Yellow)", "Update any yellow cell (budget, reserve, costs, prices, sales, stress multipliers). All 13 worksheets recalculate automatically.", INPUT_FILL),
        ("Calculated Formula Cells (Light Teal)", "Live Excel formulas — do NOT overwrite. Zero macros and zero circular references.", CALC_FILL),
        ("Financial Warning Highlight (Soft Red)", "Triggered automatically for funding gaps, peak cash shortages, negative operating profit, or reserve > budget.", WARN_FILL),
        ("Positive Operating Outcome (Soft Green)", "Triggered automatically for positive operating profit, positive closing cash, or zero funding gap.", POS_FILL),
        ("Evidence Label", f"Current workbook assumptions are labeled: {evidence_label}. Deterministic scenario calculations — NOT verified market forecasts or profitability predictions.", None),
        ("Accounting Separation", "Emergency reserve is strictly protected outside business capital. Loan proceeds are financing inflows (never revenue); loan principal repayments are financing outflows (never operating expense).", None),
        ("Unavailable Metrics ('N/A')", "Undefined ratios (e.g., break-even with zero sales, payback with negative cash flow, runway with positive cash flow) show 'N/A' rather than misleading zeros.", None),
        ("Formula Injection Guard", "All user-supplied text fields are sanitized against leading =, +, -, @ characters.", None),
    ]
    for r_idx, (title, desc, fill) in enumerate(legend_rows, start=2):
        ws_ins.append([_safe(title), _safe(desc)])
        if fill is not None:
            ws_ins[f"A{r_idx}"].fill = fill
            ws_ins[f"A{r_idx}"].font = BOLD
    _apply_print_and_freeze(ws_ins, "A2", landscape=False)

    # ==========================================================================
    # 2. Business Profile
    # ==========================================================================
    ws_prof = wb.create_sheet("Business Profile")
    ws_prof.append(["Field", "Value", "Evidence / Provenance"])
    _style_header(ws_prof, 1)
    for k, v, ev in [
        ("Project ID", project["id"], "SYSTEM"),
        ("Project Name", d["project_name"], "USER_PROVIDED"),
        ("Business Name", d["business_name"], "USER_PROVIDED"),
        ("Category", d["business_category"], "USER_PROVIDED"),
        ("Province", d["province"], "USER_PROVIDED"),
        ("District", d.get("district") or "—", "USER_PROVIDED"),
        ("Business Type", d["business_type"], "USER_PROVIDED"),
        ("Premises", premises, "USER_PROVIDED"),
        ("Currency", cur, "USER_PROVIDED"),
        ("Financial Evidence Status", evidence_label, evidence_label),
        ("Calculation Engine", "deterministic_decimal_v7_1 + live_excel_formulas", "VERIFIED_FORMULA_GRAPH"),
    ]:
        ws_prof.append([k, _safe(v), ev])
    _apply_print_and_freeze(ws_prof, "A2", landscape=False)

    # ==========================================================================
    # 3. Assumptions
    # ==========================================================================
    ws_a = wb.create_sheet("Assumptions")
    ws_a.append(["Parameter", "Value", "Cell Type", "Evidence Label", "Description"])
    _style_header(ws_a, 1)
    assump_rows = [
        ("Investment Budget", float(d.get("investment_budget") or 0), "INPUT", "USER_PROVIDED", "Total capital allocated (including emergency reserve)"),
        ("Emergency Reserve", float(d.get("emergency_reserve") or 0), "INPUT", "USER_PROVIDED", "Protected personal reserve — excluded from business cash"),
        ("Available Business Capital", "=B2-B3", "CALCULATED", "DERIVED", "Budget minus protected emergency reserve"),
        ("Working Capital Months", int(fa.get("working_capital_months", 3)), "INPUT", evidence_label, "Months of fixed expenses held as capital buffer"),
        ("Startup Contingency %", float(fa.get("contingency_pct", 0.05)), "INPUT", evidence_label, "Buffer percentage applied to direct startup costs"),
        ("Other Variable Cost %", float(fa.get("other_variable_pct", 0.0)), "INPUT", evidence_label, "Additional variable cost as % of revenue (packaging/fees)"),
        ("Monthly Tax & Interest", float(fa.get("tax_interest", 0.0)), "INPUT", evidence_label, "User-supplied monthly tax/interest outflow"),
        ("Conservative Factor", float(fa.get("conservative_factor", 0.80)), "INPUT", "SCENARIO_PARAMETER", "Downside volume multiplier (e.g., 0.80 = -20%)"),
        ("Optimistic Factor", float(fa.get("optimistic_factor", 1.20)), "INPUT", "SCENARIO_PARAMETER", "Upside volume multiplier (e.g., 1.20 = +20%)"),
        ("Initial Financing Inflow", float(fa.get("initial_financing", 0.0)), "INPUT", evidence_label, "Optional initial loan/financing inflow (NOT revenue)"),
        ("Monthly Financing Repayment", float(fa.get("monthly_financing_repayment", 0.0)), "INPUT", evidence_label, "Monthly principal repayment (NOT operating expense)"),
        ("Premises Mode", premises, "INPUT", "USER_PROVIDED", "rent / own / home / online"),
    ]
    for r_idx, (p_name, val, typ, ev_lbl, note) in enumerate(assump_rows, start=2):
        ws_a.append([p_name, val, typ, ev_lbl, note])
        ws_a[f"B{r_idx}"].fill = INPUT_FILL if typ == "INPUT" else CALC_FILL
        if typ == "CALCULATED":
            ws_a[f"B{r_idx}"].font = BOLD
        if "%" in p_name:
            ws_a[f"B{r_idx}"].number_format = PCT_FMT
        elif p_name in ("Working Capital Months",):
            ws_a[f"B{r_idx}"].number_format = INT_FMT
        elif p_name in ("Conservative Factor", "Optimistic Factor"):
            ws_a[f"B{r_idx}"].number_format = "0.00"
        elif isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("=")):
            ws_a[f"B{r_idx}"].number_format = cur_fmt

    # Warn if Available Business Capital < 0 (Reserve > Budget)
    _add_pos_neg_cf(ws_a, "B4:B4", warn_below_zero=True)

    # Seasonal factors M1..M12 at rows 16..27
    ws_a["A15"] = "Month Index"
    ws_a["B15"] = "Seasonal Factor"
    ws_a["C15"] = "Cell Type"
    ws_a["D15"] = "Evidence Label"
    ws_a["E15"] = "Notes"
    _style_header(ws_a, 15, fill=SUBHEADER_FILL)
    sfs = fa.get("seasonal_factors") or [1.0] * 12
    for i, sf in enumerate(sfs, start=1):
        rr = 15 + i
        ws_a.cell(rr, 1, f"M{i}")
        ws_a.cell(rr, 2, float(sf)).fill = INPUT_FILL
        ws_a.cell(rr, 2).number_format = "0.00"
        ws_a.cell(rr, 3, "INPUT")
        ws_a.cell(rr, 4, evidence_label)
        ws_a.cell(rr, 5, "Monthly demand seasonality multiplier (1.00 = baseline)")

    # Stress Test Multipliers at rows 30..38 (editable inputs!)
    ws_a["A29"] = "Stress Parameter"
    ws_a["B29"] = "Value"
    ws_a["C29"] = "Cell Type"
    ws_a["D29"] = "Evidence Label"
    ws_a["E29"] = "Description"
    _style_header(ws_a, 29, fill=SUBHEADER_FILL)
    stress_params = [
        ("Stress: Revenue -10% Factor", 0.90, "10% revenue drop multiplier"),
        ("Stress: Revenue -20% Factor", 0.80, "20% revenue drop multiplier"),
        ("Stress: Revenue -30% Factor", 0.70, "30% revenue drop multiplier"),
        ("Stress: Rent +10% Factor", 1.10, "10% monthly rent increase multiplier"),
        ("Stress: Rent +20% Factor", 1.20, "20% monthly rent increase multiplier"),
        ("Stress: Salary +20% Factor", 1.20, "20% monthly salary increase multiplier"),
        ("Stress: Product Cost +20% Factor", 1.20, "20% unit COGS increase multiplier"),
        ("Stress: Zero-Sales Initial Months", 3, "Number of initial months with zero revenue"),
        ("Stress: Combined Adverse (Rev / Rent / Salary / COGS)", 0.80, "Rev=0.80 (B38), Rent=1.15 (C38), Salary=1.10 (D38), COGS=1.15 (E38)"),
    ]
    for offset, (sp_name, sp_val, sp_desc) in enumerate(stress_params):
        rr = 30 + offset
        ws_a.cell(rr, 1, sp_name)
        ws_a.cell(rr, 2, sp_val).fill = INPUT_FILL
        ws_a.cell(rr, 2).number_format = INT_FMT if isinstance(sp_val, int) else "0.00"
        if rr == 38:
            # Combined adverse multipliers in B38, C38, D38, E38
            ws_a.cell(rr, 3, 1.15).fill = INPUT_FILL
            ws_a.cell(rr, 3).number_format = "0.00"
            ws_a.cell(rr, 4, 1.10).fill = INPUT_FILL
            ws_a.cell(rr, 4).number_format = "0.00"
            ws_a.cell(rr, 5, 1.15).fill = INPUT_FILL
            ws_a.cell(rr, 5).number_format = "0.00"
        else:
            ws_a.cell(rr, 3, "INPUT")
            ws_a.cell(rr, 4, "STRESS_PARAMETER")
            ws_a.cell(rr, 5, sp_desc)

    # Data validations on Assumptions
    dv_nonneg = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=False)
    ws_a.add_data_validation(dv_nonneg)
    dv_nonneg.add("B2:B3")
    dv_nonneg.add("B8:B8")
    dv_nonneg.add("B11:B12")
    dv_pct = DataValidation(type="decimal", operator="between", formula1="0", formula2="0.8", allow_blank=False)
    ws_a.add_data_validation(dv_pct)
    dv_pct.add("B6:B7")
    dv_wc = DataValidation(type="whole", operator="between", formula1="0", formula2="24", allow_blank=False)
    ws_a.add_data_validation(dv_wc)
    dv_wc.add("B5:B5")
    dv_prem = DataValidation(type="list", formula1='"rent,own,home,online"', allow_blank=False)
    ws_a.add_data_validation(dv_prem)
    dv_prem.add("B13:B13")
    _apply_print_and_freeze(ws_a, "A2", landscape=True)

    # ==========================================================================
    # 4. Startup Costs
    # ==========================================================================
    ws_st = wb.create_sheet("Startup Costs")
    ws_st.append(["Startup Cost Item", f"Amount ({cur})", "Cell Type", "Evidence Label"])
    _style_header(ws_st, 1)
    rent_dep = 0.0 if premises in ("own", "home", "online") else float(fa.get("rental_deposit") or 0)
    st_items = [
        ("Equipment", float(fa.get("equipment") or 0)),
        ("Initial Inventory", float(fa.get("initial_inventory") or 0)),
        ("Renovation", float(fa.get("renovation") or 0)),
        ("Setup Expenses", float(fa.get("setup_expenses") or 0)),
        ("Rental Deposit", rent_dep),
        ("Marketing Launch", float(fa.get("marketing_launch") or 0)),
        ("Other Startup Expenses", float(fa.get("other_startup") or 0)),
    ]
    for idx, (lbl, amt) in enumerate(st_items, start=2):
        ws_st.append([lbl, amt, "INPUT", evidence_label])
        ws_st[f"B{idx}"].fill = INPUT_FILL
        ws_st[f"B{idx}"].number_format = cur_fmt
    st_calc_rows = [
        ("Direct Startup Subtotal", "=SUM(B2:B8)", "CALCULATED", "DERIVED"),
        ("Contingency", "=ROUND(B9*Assumptions!B6,2)", "CALCULATED", "DERIVED"),
        ("Total Startup Investment", "=B9+B10", "CALCULATED", "DERIVED"),
        ("Working Capital Reserve", "='Monthly Expenses'!B11*Assumptions!B5", "CALCULATED", "DERIVED"),
        ("Total Required Capital", "=B11+B12", "CALCULATED", "DERIVED"),
        ("Funding Gap", "=MAX(0,B13-Assumptions!B4)", "CALCULATED", "DERIVED"),
        ("Remaining Available Budget", "=Assumptions!B4-B13", "CALCULATED", "DERIVED"),
    ]
    for idx, row_vals in enumerate(st_calc_rows, start=9):
        ws_st.append(list(row_vals))
        ws_st[f"B{idx}"].fill = CALC_FILL
        ws_st[f"B{idx}"].font = BOLD
        ws_st[f"B{idx}"].number_format = cur_fmt
    dv_st = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0")
    ws_st.add_data_validation(dv_st)
    dv_st.add("B2:B8")
    _add_pos_neg_cf(ws_st, "B14:B14", warn_below_zero=False)
    _add_pos_neg_cf(ws_st, "B15:B15", warn_below_zero=True)
    _apply_print_and_freeze(ws_st, "A2", landscape=False)

    # ==========================================================================
    # 5. Monthly Expenses
    # ==========================================================================
    ws_ex = wb.create_sheet("Monthly Expenses")
    ws_ex.append(["Monthly Fixed Expense", f"Amount ({cur})", "Cell Type", "Evidence Label"])
    _style_header(ws_ex, 1)
    eff_rent = 0.0 if premises in ("own", "home", "online") else float(fa.get("rent") or 0)
    ex_items = [
        ("Rent", eff_rent),
        ("Salaries", float(fa.get("salaries") or 0)),
        ("Electricity", float(fa.get("electricity") or 0)),
        ("Water", float(fa.get("water") or 0)),
        ("Internet", float(fa.get("internet") or 0)),
        ("Transportation", float(fa.get("transportation") or 0)),
        ("Marketing", float(fa.get("marketing") or 0)),
        ("Maintenance", float(fa.get("maintenance") or 0)),
        ("Other Fixed Expenses", float(fa.get("other_fixed") or 0)),
    ]
    for idx, (lbl, amt) in enumerate(ex_items, start=2):
        ws_ex.append([lbl, amt, "INPUT", evidence_label])
        ws_ex[f"B{idx}"].fill = INPUT_FILL
        ws_ex[f"B{idx}"].number_format = cur_fmt
    ws_ex.append(["Total Monthly Fixed Expenses", "=SUM(B2:B10)", "CALCULATED", "DERIVED"])
    ws_ex["B11"].fill = CALC_FILL
    ws_ex["B11"].font = BOLD
    ws_ex["B11"].number_format = cur_fmt
    dv_ex = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0")
    ws_ex.add_data_validation(dv_ex)
    dv_ex.add("B2:B10")
    _apply_print_and_freeze(ws_ex, "A2", landscape=False)

    # ==========================================================================
    # 6. Products and Services (15 interactive slots -> Row 17 Total)
    # ==========================================================================
    ws_pr = wb.create_sheet("Products and Services")
    ws_pr.append([
        "Product / Service", "Selling Price", "Unit Cost", "Daily Sales",
        "Operating Days", "Monthly Qty", "Monthly Revenue", "Monthly COGS", "Contribution Margin %",
    ])
    _style_header(ws_pr, 1)
    products = (fa.get("products") or [])[:PRODUCT_SLOTS]
    for slot in range(PRODUCT_SLOTS):
        r = slot + 2
        if slot < len(products):
            prod = products[slot]
            p_name = _safe(prod["name"])
            p_price = float(prod["selling_price"])
            p_cost = float(prod["unit_cost"])
            p_daily = int(prod["expected_daily_sales"])
            p_days = int(prod["operating_days"])
        else:
            p_name, p_price, p_cost, p_daily, p_days = "", 0.0, 0.0, 0, 26
        ws_pr.append([
            p_name, p_price, p_cost, p_daily, p_days,
            f"=D{r}*E{r}",
            f"=ROUND(B{r}*F{r},2)",
            f"=ROUND(C{r}*F{r},2)",
            f'=IF(B{r}>0,(B{r}-C{r})/B{r},"N/A")',
        ])
        for col in ("A", "B", "C", "D", "E"):
            ws_pr[f"{col}{r}"].fill = INPUT_FILL
        for col in ("F", "G", "H", "I"):
            ws_pr[f"{col}{r}"].fill = CALC_FILL
        for col in ("B", "C", "G", "H"):
            ws_pr[f"{col}{r}"].number_format = cur_fmt
        for col in ("D", "E", "F"):
            ws_pr[f"{col}{r}"].number_format = INT_FMT
        ws_pr[f"I{r}"].number_format = PCT_FMT

    tot_r = PRODUCT_TOTAL_ROW
    ws_pr[f"A{tot_r}"] = "TOTAL STEADY MONTHLY"
    ws_pr[f"A{tot_r}"].font = BOLD
    ws_pr[f"F{tot_r}"] = f"=SUM(F2:F{tot_r - 1})"
    ws_pr[f"G{tot_r}"] = f"=SUM(G2:G{tot_r - 1})"
    ws_pr[f"H{tot_r}"] = f"=SUM(H2:H{tot_r - 1})"
    ws_pr[f"I{tot_r}"] = f'=IF(G{tot_r}>0,(G{tot_r}-H{tot_r})/G{tot_r},"N/A")'
    for col in ("F", "G", "H", "I"):
        ws_pr[f"{col}{tot_r}"].fill = CALC_FILL
        ws_pr[f"{col}{tot_r}"].font = BOLD
    ws_pr[f"F{tot_r}"].number_format = INT_FMT
    for col in ("G", "H"):
        ws_pr[f"{col}{tot_r}"].number_format = cur_fmt
    ws_pr[f"I{tot_r}"].number_format = PCT_FMT

    dv_pr_nonneg = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0")
    ws_pr.add_data_validation(dv_pr_nonneg)
    dv_pr_nonneg.add(f"B2:D{tot_r - 1}")
    dv_days = DataValidation(type="whole", operator="between", formula1="1", formula2="31")
    ws_pr.add_data_validation(dv_days)
    dv_days.add(f"E2:E{tot_r - 1}")
    _apply_print_and_freeze(ws_pr, "A2", landscape=True)

    # ==========================================================================
    # 7. Revenue (12-Month Schedule — Base / Conservative / Optimistic)
    # ==========================================================================
    ws_rev = wb.create_sheet("Revenue")
    ws_rev.append([
        "Month", "Seasonal Factor", "Base Revenue", "Conservative Revenue",
        "Optimistic Revenue", "Base COGS", "Conservative COGS", "Optimistic COGS",
    ])
    _style_header(ws_rev, 1)
    for m in range(1, 13):
        r = m + 1
        ws_rev.append([
            f"M{m}",
            f"=Assumptions!B{15 + m}",
            f"=ROUND('Products and Services'!$G${tot_r}*B{r},2)",
            f"=ROUND(C{r}*Assumptions!$B$9,2)",
            f"=ROUND(C{r}*Assumptions!$B$10,2)",
            f"=ROUND('Products and Services'!$H${tot_r}*B{r},2)",
            f"=ROUND(F{r}*Assumptions!$B$9,2)",
            f"=ROUND(F{r}*Assumptions!$B$10,2)",
        ])
        ws_rev[f"B{r}"].number_format = "0.00"
        for col in ("C", "D", "E", "F", "G", "H"):
            ws_rev[f"{col}{r}"].number_format = cur_fmt
            ws_rev[f"{col}{r}"].fill = CALC_FILL
    ws_rev.append([
        "ANNUAL TOTAL", "",
        "=SUM(C2:C13)", "=SUM(D2:D13)", "=SUM(E2:E13)",
        "=SUM(F2:F13)", "=SUM(G2:G13)", "=SUM(H2:H13)",
    ])
    for col in ("C", "D", "E", "F", "G", "H"):
        ws_rev[f"{col}14"].font = BOLD
        ws_rev[f"{col}14"].fill = CALC_FILL
        ws_rev[f"{col}14"].number_format = cur_fmt
    _apply_print_and_freeze(ws_rev, "A2", landscape=True)

    # ==========================================================================
    # 8. Break-even (Zero-Division Safe — Never Misleading Zeros)
    # ==========================================================================
    ws_be = wb.create_sheet("Break-even")
    ws_be.append(["Break-Even Metric", "Formula Result", "Notes"])
    _style_header(ws_be, 1)
    be_rows = [
        ("Monthly Fixed Expenses", "='Monthly Expenses'!B11", cur_fmt, "Total monthly fixed operating costs"),
        ("Blended Contribution Margin Ratio", f'=IF(ISNUMBER(\'Products and Services\'!I{tot_r}),MAX(0,\'Products and Services\'!I{tot_r}-Assumptions!B7),"N/A")', PCT_FMT, "Gross margin ratio minus other variable %"),
        ("Break-Even Monthly Revenue", '=IF(ISNUMBER(B3),IF(B3>0,ROUND(B2/B3,2),"N/A"),"N/A")', cur_fmt, "Fixed expenses / contribution margin ratio ('N/A' if margin <= 0)"),
        ("Average Unit Margin", f'=IF(\'Products and Services\'!F{tot_r}>0,(\'Products and Services\'!G{tot_r}-\'Products and Services\'!H{tot_r}-\'Products and Services\'!G{tot_r}*Assumptions!B7)/\'Products and Services\'!F{tot_r},"N/A")', cur_fmt, "Weighted average contribution margin per unit"),
        ("Break-Even Monthly Units", '=IF(ISNUMBER(B5),IF(B5>0,ROUNDUP(B2/B5,0),"N/A"),"N/A")', INT_FMT, "Units/month required to cover fixed costs"),
        ("Average Operating Days / Month", f'=IF(COUNTIF(\'Products and Services\'!D2:D{tot_r - 1},">0")>0,ROUND(AVERAGEIF(\'Products and Services\'!D2:D{tot_r - 1},">0",\'Products and Services\'!E2:E{tot_r - 1}),0),26)', INT_FMT, "Average operating days across active products"),
        ("Required Daily Sales (Units/Day)", '=IF(ISNUMBER(B6),ROUNDUP(B6/MAX(1,B7),0),"N/A")', INT_FMT, "Break-even monthly units divided by average operating days"),
    ]
    for r_idx, (lbl, fml, fmt, note) in enumerate(be_rows, start=2):
        ws_be.append([lbl, fml, note])
        ws_be[f"B{r_idx}"].fill = CALC_FILL
        ws_be[f"B{r_idx}"].font = BOLD
        ws_be[f"B{r_idx}"].number_format = fmt
    _apply_print_and_freeze(ws_be, "A2", landscape=False)

    # ==========================================================================
    # 9. Cash Flow (12-Month Reconciled Formulas + Runway / Payback / ROI)
    # ==========================================================================
    ws_cf = wb.create_sheet("Cash Flow")
    ws_cf.append([
        "Month", "Opening Cash", "Revenue", "COGS", "Gross Profit",
        "Operating Expenses", "Operating Profit", "Tax & Interest",
        "Financing CF", "Net Cash Movement", "Closing Cash",
    ])
    _style_header(ws_cf, 1)
    for m in range(1, 13):
        r = m + 1
        opening_formula = "=Assumptions!B4+Assumptions!B11-'Startup Costs'!B11" if m == 1 else f"=K{r - 1}"
        ws_cf.append([
            f"M{m}",
            opening_formula,
            f"=Revenue!C{r}",
            f"=Revenue!F{r}",
            f"=C{r}-D{r}",
            f"='Monthly Expenses'!$B$11+ROUND(C{r}*Assumptions!$B$7,2)",
            f"=E{r}-F{r}",
            "=Assumptions!$B$8",
            "=-Assumptions!$B$12",
            f"=G{r}-H{r}+I{r}",
            f"=B{r}+J{r}",
        ])
        for col in ("B", "C", "D", "E", "F", "G", "H", "I", "J", "K"):
            ws_cf[f"{col}{r}"].number_format = cur_fmt
            ws_cf[f"{col}{r}"].fill = CALC_FILL
    ws_cf.append([
        "ANNUAL / ENDING", "=B2", "=SUM(C2:C13)", "=SUM(D2:D13)", "=SUM(E2:E13)",
        "=SUM(F2:F13)", "=SUM(G2:G13)", "=SUM(H2:H13)", "=SUM(I2:I13)", "=SUM(J2:J13)", "=K13",
    ])
    for col in ("B", "C", "D", "E", "F", "G", "H", "I", "J", "K"):
        ws_cf[f"{col}14"].font = BOLD
        ws_cf[f"{col}14"].fill = CALC_FILL
        ws_cf[f"{col}14"].number_format = cur_fmt

    ws_cf.append(["Reconciliation Check (Must = 0.00)", "", "", "", "", "", "", "", "", "", "=ROUND(K13-(B2+J14),2)"])
    ws_cf["K15"].font = BOLD
    ws_cf["K15"].number_format = cur_fmt

    cf_kpis = [
        ("Peak Cash Shortage", "=MAX(0,-MIN(B2,K2:K13))", cur_fmt),
        ("Cash Runway (Months)", '=IF(J14<0,ROUND(MAX(0,B2)/(-J14/12),2),"N/A")', NUM_FMT),
        ("Payback Period (Months)", '=IF(AND(J14>0,\'Startup Costs\'!B13>0),ROUND(\'Startup Costs\'!B13/(J14/12),2),"N/A")', NUM_FMT),
        ("Annual ROI %", '=IF(AND(\'Startup Costs\'!B13>0,C14>0),ROUND((G14-H14)/\'Startup Costs\'!B13,4),"N/A")', PCT_FMT),
    ]
    for offset, (lbl, fml, fmt) in enumerate(cf_kpis):
        rr = 16 + offset
        ws_cf.cell(rr, 1, lbl).font = BOLD
        ws_cf.cell(rr, 2, fml).fill = CALC_FILL
        ws_cf.cell(rr, 2).font = BOLD
        ws_cf.cell(rr, 2).number_format = fmt

    _add_pos_neg_cf(ws_cf, "G2:G14", warn_below_zero=True)
    _add_pos_neg_cf(ws_cf, "K2:K14", warn_below_zero=True)
    _add_pos_neg_cf(ws_cf, "B16:B16", warn_below_zero=False)
    _apply_print_and_freeze(ws_cf, "B2", landscape=True)

    # ==========================================================================
    # 10. Scenario Comparison (100% LIVE EXCEL FORMULAS — ZERO STATIC NUMBERS!)
    # ==========================================================================
    ws_sc = wb.create_sheet("Scenario Comparison")
    ws_sc.append([
        "Scenario", "Volume Factor", "Annual Revenue", "Annual COGS",
        "Annual Gross Profit", "Annual Operating Expenses", "Annual Operating Profit",
        "Annual Net Cash Movement", "Month-12 Closing Cash", "Peak Cash Shortage",
        "Annual ROI %", "Payback (Months)", "Cash Runway (Months)", "Cash Reconciled",
    ])
    _style_header(ws_sc, 1)

    # Monthly cash matrix below (rows 8..10) so Conservative, Base, Optimistic compute EXACT M12 cash & peak shortage
    ws_sc["A7"] = "Scenario Monthly Closing Cash Schedule (Live Formulas)"
    for idx, hdr in enumerate(["Scenario", "M0 Opening"] + [f"M{m}" for m in range(1, 13)], start=1):
        ws_sc.cell(7, idx, hdr)
    _style_header(ws_sc, 7, fill=SUBHEADER_FILL)

    scenario_defs = [
        # (Label, summary_row, sched_row, factor_formula, rev_col, cogs_col)
        ("Conservative", 2, 8, "=Assumptions!$B$9", "D", "G"),
        ("Base", 3, 9, "=1", "C", "F"),
        ("Optimistic", 4, 10, "=Assumptions!$B$10", "E", "H"),
    ]
    for sc_label, s_row, m_row, fac_fml, rev_col, cogs_col in scenario_defs:
        # Build monthly closing cash row M0..M12 at row m_row
        ws_sc.cell(m_row, 1, sc_label).font = BOLD
        ws_sc.cell(m_row, 2, "=Assumptions!$B$4+Assumptions!$B$11-'Startup Costs'!$B$11")
        ws_sc.cell(m_row, 2).number_format = cur_fmt
        ws_sc.cell(m_row, 2).fill = CALC_FILL
        for m in range(1, 13):
            col_idx = m + 2  # C=3 .. N=14
            prev_col = openpyxl.utils.get_column_letter(col_idx - 1)
            r_rev = m + 1
            # Exact monthly closing cash formula matching Python Decimal build_projection
            ws_sc.cell(
                m_row,
                col_idx,
                f"={prev_col}{m_row}+(Revenue!{rev_col}{r_rev}-Revenue!{cogs_col}{r_rev}"
                f"-('Monthly Expenses'!$B$11+ROUND(Revenue!{rev_col}{r_rev}*Assumptions!$B$7,2))"
                f"-Assumptions!$B$8-Assumptions!$B$12)",
            )
            ws_sc.cell(m_row, col_idx).number_format = cur_fmt
            ws_sc.cell(m_row, col_idx).fill = CALC_FILL

        # Build summary row s_row referencing Revenue & monthly schedule (100% formulas!)
        ws_sc.cell(s_row, 1, sc_label).font = BOLD
        ws_sc.cell(s_row, 2, fac_fml).number_format = "0.00"
        ws_sc.cell(s_row, 3, f"=Revenue!{rev_col}14")
        ws_sc.cell(s_row, 4, f"=Revenue!{cogs_col}14")
        ws_sc.cell(s_row, 5, f"=C{s_row}-D{s_row}")
        # Sum exact monthly rounded variable opex + 12 * fixed
        var_sum = "+".join(f"ROUND(Revenue!{rev_col}{m + 1}*Assumptions!$B$7,2)" for m in range(1, 13))
        ws_sc.cell(s_row, 6, f"=12*'Monthly Expenses'!$B$11+({var_sum})")
        ws_sc.cell(s_row, 7, f"=E{s_row}-F{s_row}")
        ws_sc.cell(s_row, 8, f"=G{s_row}-12*Assumptions!$B$8-12*Assumptions!$B$12")
        ws_sc.cell(s_row, 9, f"=N{m_row}")
        ws_sc.cell(s_row, 10, f"=MAX(0,-MIN(B{m_row}:N{m_row}))")
        ws_sc.cell(s_row, 11, f'=IF(AND(\'Startup Costs\'!$B$13>0,C{s_row}>0),ROUND((G{s_row}-12*Assumptions!$B$8)/\'Startup Costs\'!$B$13,4),"N/A")')
        ws_sc.cell(s_row, 12, f'=IF(AND(H{s_row}>0,\'Startup Costs\'!$B$13>0),ROUND(\'Startup Costs\'!$B$13/(H{s_row}/12),2),"N/A")')
        ws_sc.cell(s_row, 13, f'=IF(H{s_row}<0,ROUND(MAX(0,B{m_row})/(-H{s_row}/12),2),"N/A")')
        ws_sc.cell(s_row, 14, f'=IF(ABS(N{m_row}-(B{m_row}+H{s_row}))<0.01,"YES","NO")')

        for col_i in range(2, 15):
            ws_sc.cell(s_row, col_i).fill = CALC_FILL
        for col_i in (3, 4, 5, 6, 7, 8, 9, 10):
            ws_sc.cell(s_row, col_i).number_format = cur_fmt
        ws_sc.cell(s_row, 11).number_format = PCT_FMT
        ws_sc.cell(s_row, 12).number_format = NUM_FMT
        ws_sc.cell(s_row, 13).number_format = NUM_FMT

    _add_pos_neg_cf(ws_sc, "G2:G4", warn_below_zero=True)
    _add_pos_neg_cf(ws_sc, "I2:I4", warn_below_zero=True)
    _add_pos_neg_cf(ws_sc, "J2:J4", warn_below_zero=False)
    _apply_print_and_freeze(ws_sc, "B2", landscape=True)

    # ==========================================================================
    # 11. Stress Testing (100% LIVE EXCEL FORMULAS — ALL 9 STRESS SCENARIOS!)
    # ==========================================================================
    ws_str = wb.create_sheet("Stress Testing")
    ws_str.append([
        "Stress Scenario", "Rev Factor", "Rent Factor", "Salary Factor",
        "COGS Factor", "Zero-Sales Mo", "Monthly Fixed", "Annual Revenue",
        "Annual Operating Profit", "Annual Net Cash", "Month-12 Closing Cash",
        "Peak Cash Shortage", "Cash Runway (Mo)", "Cash Reconciled",
    ])
    _style_header(ws_str, 1)

    ws_str["A13"] = "Stress Scenario Monthly Closing Cash Schedule (Live Formulas)"
    for idx, hdr in enumerate(["Stress Scenario", "M0 Opening"] + [f"M{m}" for m in range(1, 13)], start=1):
        ws_str.cell(13, idx, hdr)
    _style_header(ws_str, 13, fill=SUBHEADER_FILL)

    stress_defs = [
        ("Revenue -10%", "=Assumptions!$B$30", "=1", "=1", "=1", "=0"),
        ("Revenue -20%", "=Assumptions!$B$31", "=1", "=1", "=1", "=0"),
        ("Revenue -30%", "=Assumptions!$B$32", "=1", "=1", "=1", "=0"),
        ("Rent +10%", "=1", "=Assumptions!$B$33", "=1", "=1", "=0"),
        ("Rent +20%", "=1", "=Assumptions!$B$34", "=1", "=1", "=0"),
        ("Salary +20%", "=1", "=1", "=Assumptions!$B$35", "=1", "=0"),
        ("Product Cost +20%", "=1", "=1", "=1", "=Assumptions!$B$36", "=0"),
        ("Three Months Zero Sales", "=1", "=1", "=1", "=1", "=Assumptions!$B$37"),
        ("Combined Adverse", "=Assumptions!$B$38", "=Assumptions!$C$38", "=Assumptions!$D$38", "=Assumptions!$E$38", "=0"),
    ]

    for idx_s, (st_lbl, f_rev, f_rent, f_sal, f_cogs, f_zero) in enumerate(stress_defs):
        s_row = 2 + idx_s      # Summary rows 2..10
        m_row = 14 + idx_s     # Monthly cash schedule rows 14..22

        ws_str.cell(s_row, 1, st_lbl).font = BOLD
        ws_str.cell(s_row, 2, f_rev).number_format = "0.00"
        ws_str.cell(s_row, 3, f_rent).number_format = "0.00"
        ws_str.cell(s_row, 4, f_sal).number_format = "0.00"
        ws_str.cell(s_row, 5, f_cogs).number_format = "0.00"
        ws_str.cell(s_row, 6, f_zero).number_format = INT_FMT
        # Adjusted monthly fixed expenses: base_fixed + rent*(rent_mult-1) + salary*(salary_mult-1)
        ws_str.cell(
            s_row,
            7,
            f"=ROUND('Monthly Expenses'!$B$11+'Monthly Expenses'!$B$2*(C{s_row}-1)+'Monthly Expenses'!$B$3*(D{s_row}-1),2)",
        )

        # Build exact M0..M12 monthly closing cash schedule for this stress scenario
        ws_str.cell(m_row, 1, st_lbl).font = BOLD
        ws_str.cell(m_row, 2, "=Assumptions!$B$4+Assumptions!$B$11-'Startup Costs'!$B$11")
        ws_str.cell(m_row, 2).number_format = cur_fmt
        ws_str.cell(m_row, 2).fill = CALC_FILL

        rev_terms = []
        cogs_terms = []
        var_terms = []
        for m in range(1, 13):
            col_idx = m + 2
            prev_col = openpyxl.utils.get_column_letter(col_idx - 1)
            r_rev = m + 1
            # Effective monthly revenue & cogs respecting zero-sales months AND seasonal factor
            m_rev = f"IF({m}<=$F${s_row},0,ROUND('Products and Services'!$G${tot_r}*$B${s_row}*Assumptions!$B${15 + m},2))"
            m_cogs = f"IF({m}<=$F${s_row},0,ROUND('Products and Services'!$H${tot_r}*$B${s_row}*$E${s_row}*Assumptions!$B${15 + m},2))"
            m_var = f"ROUND(({m_rev})*Assumptions!$B$7,2)"
            rev_terms.append(m_rev)
            cogs_terms.append(m_cogs)
            var_terms.append(m_var)
            ws_str.cell(
                m_row,
                col_idx,
                f"={prev_col}{m_row}+( ({m_rev}) - ({m_cogs}) - ($G${s_row} + {m_var}) - Assumptions!$B$8 - Assumptions!$B$12 )",
            )
            ws_str.cell(m_row, col_idx).number_format = cur_fmt
            ws_str.cell(m_row, col_idx).fill = CALC_FILL

        # Summary formulas referencing exact monthly terms & monthly closing cash schedule
        ws_str.cell(s_row, 8, "=" + "+".join(rev_terms))
        ws_str.cell(
            s_row,
            9,
            f"=H{s_row}-(" + "+".join(cogs_terms) + f")-(12*G{s_row}+" + "+".join(var_terms) + ")",
        )
        ws_str.cell(s_row, 10, f"=I{s_row}-12*Assumptions!$B$8-12*Assumptions!$B$12")
        ws_str.cell(s_row, 11, f"=N{m_row}")
        ws_str.cell(s_row, 12, f"=MAX(0,-MIN(B{m_row}:N{m_row}))")
        ws_str.cell(s_row, 13, f'=IF(J{s_row}<0,ROUND(MAX(0,B{m_row})/(-J{s_row}/12),2),"N/A")')
        ws_str.cell(s_row, 14, f'=IF(ABS(N{m_row}-(B{m_row}+J{s_row}))<0.01,"YES","NO")')

        for col_i in range(2, 15):
            ws_str.cell(s_row, col_i).fill = CALC_FILL
        for col_i in (7, 8, 9, 10, 11, 12):
            ws_str.cell(s_row, col_i).number_format = cur_fmt
        ws_str.cell(s_row, 13).number_format = NUM_FMT

    _add_pos_neg_cf(ws_str, "I2:I10", warn_below_zero=True)
    _add_pos_neg_cf(ws_str, "K2:K10", warn_below_zero=True)
    _add_pos_neg_cf(ws_str, "L2:L10", warn_below_zero=False)
    _apply_print_and_freeze(ws_str, "B2", landscape=True)

    # ==========================================================================
    # 12. Supplier Comparison (20 editable quotation slots + =SUM)
    # ==========================================================================
    ws_sup = wb.create_sheet("Supplier Comparison")
    ws_sup.append(["Item Name", "Supplier Name", "Category", "Unit Price", "Quantity", "Line Total", "Verified By User", "Notes"])
    _style_header(ws_sup, 1)
    quotes = (sup.get("quotation_worksheet") or [])[:SUPPLIER_SLOTS]
    for slot in range(SUPPLIER_SLOTS):
        r = slot + 2
        if slot < len(quotes):
            q = quotes[slot]
            vals = [
                _safe(q["item_name"]), _safe(q["supplier_name"]), _safe(q["category"]),
                float(q["unit_price"]), int(q["quantity"]), f"=ROUND(D{r}*E{r},2)",
                "Yes" if q["verified_by_user"] else "No", _safe(q.get("notes", "")),
            ]
        else:
            vals = ["", "", "", 0.0, 0, f"=ROUND(D{r}*E{r},2)", "No", ""]
        ws_sup.append(vals)
        for col in ("A", "B", "C", "D", "E", "G", "H"):
            ws_sup[f"{col}{r}"].fill = INPUT_FILL
        ws_sup[f"F{r}"].fill = CALC_FILL
        ws_sup[f"D{r}"].number_format = cur_fmt
        ws_sup[f"E{r}"].number_format = INT_FMT
        ws_sup[f"F{r}"].number_format = cur_fmt
    sup_tot_row = SUPPLIER_SLOTS + 2
    ws_sup[f"E{sup_tot_row}"] = "TOTAL QUOTED"
    ws_sup[f"E{sup_tot_row}"].font = BOLD
    ws_sup[f"F{sup_tot_row}"] = f"=SUM(F2:F{sup_tot_row - 1})"
    ws_sup[f"F{sup_tot_row}"].fill = CALC_FILL
    ws_sup[f"F{sup_tot_row}"].font = BOLD
    ws_sup[f"F{sup_tot_row}"].number_format = cur_fmt
    _apply_print_and_freeze(ws_sup, "A2", landscape=True)

    # ==========================================================================
    # 13. Financial Dashboard (100% Live KPIs + 3 Titled Charts)
    # ==========================================================================
    ws_dash = wb.create_sheet("Financial Dashboard")
    ws_dash.append(["SmartRobor AI V7.1 — Financial Dashboard", f"Currency: {cur}", "Evidence Status"])
    _style_header(ws_dash, 1)
    kpis = [
        ("Investment Budget", "=Assumptions!B2", cur_fmt, "USER_PROVIDED"),
        ("Protected Emergency Reserve", "=Assumptions!B3", cur_fmt, "USER_PROVIDED"),
        ("Available Investment Capital", "=Assumptions!B4", cur_fmt, "DERIVED"),
        ("Total Startup Investment", "='Startup Costs'!B11", cur_fmt, evidence_label),
        ("Working Capital Reserve", "='Startup Costs'!B12", cur_fmt, evidence_label),
        ("Total Required Capital", "='Startup Costs'!B13", cur_fmt, evidence_label),
        ("Funding Gap", "='Startup Costs'!B14", cur_fmt, "DERIVED"),
        ("Monthly Fixed Expenses", "='Monthly Expenses'!B11", cur_fmt, evidence_label),
        ("Blended Contribution Margin %", "='Break-even'!B3", PCT_FMT, "DERIVED"),
        ("Break-Even Monthly Revenue", "='Break-even'!B4", cur_fmt, "DERIVED"),
        ("Break-Even Monthly Units", "='Break-even'!B6", INT_FMT, "DERIVED"),
        ("Base Annual Revenue", "='Cash Flow'!C14", cur_fmt, evidence_label),
        ("Base Annual Gross Profit", "='Cash Flow'!E14", cur_fmt, "DERIVED"),
        ("Base Annual Operating Profit", "='Cash Flow'!G14", cur_fmt, "DERIVED"),
        ("Month-12 Closing Cash", "='Cash Flow'!K13", cur_fmt, "DERIVED"),
        ("Peak Cash Shortage", "='Cash Flow'!B16", cur_fmt, "DERIVED"),
        ("Cash Runway (Months)", "='Cash Flow'!B17", NUM_FMT, "DERIVED"),
        ("Payback Period (Months)", "='Cash Flow'!B18", NUM_FMT, "DERIVED"),
        ("Annual ROI %", "='Cash Flow'!B19", PCT_FMT, "DERIVED"),
        ("Cash Flow Reconciliation Diff", "='Cash Flow'!K15", cur_fmt, "VERIFIED"),
    ]
    for r_idx, (lbl, formula, fmt, ev_tag) in enumerate(kpis, start=2):
        ws_dash.append([lbl, formula, ev_tag])
        ws_dash[f"B{r_idx}"].fill = CALC_FILL
        ws_dash[f"B{r_idx}"].font = BOLD
        ws_dash[f"B{r_idx}"].number_format = fmt

    _add_pos_neg_cf(ws_dash, "B8:B8", warn_below_zero=False)    # Funding Gap
    _add_pos_neg_cf(ws_dash, "B15:B16", warn_below_zero=True)   # Operating Profit & M12 Cash
    _add_pos_neg_cf(ws_dash, "B17:B17", warn_below_zero=False)  # Peak Cash Shortage

    # Chart 1: 12-Month Closing Cash Flow LineChart
    line_chart = LineChart()
    line_chart.title = f"12-Month Closing Cash Flow — Base Scenario ({cur})"
    line_chart.y_axis.title = cur
    line_chart.x_axis.title = "Month"
    line_chart.width = 16
    line_chart.height = 9
    data_ref = Reference(ws_cf, min_col=11, min_row=1, max_row=13)
    cats_ref = Reference(ws_cf, min_col=1, min_row=2, max_row=13)
    line_chart.add_data(data_ref, titles_from_data=True)
    line_chart.set_categories(cats_ref)
    ws_dash.add_chart(line_chart, "E2")

    # Chart 2: Startup Cost Breakdown BarChart
    bar_chart = BarChart()
    bar_chart.title = f"Direct Startup Cost Breakdown ({cur})"
    bar_chart.y_axis.title = cur
    bar_chart.x_axis.title = "Cost Item"
    bar_chart.width = 16
    bar_chart.height = 9
    bar_data = Reference(ws_st, min_col=2, min_row=1, max_row=8)
    bar_cats = Reference(ws_st, min_col=1, min_row=2, max_row=8)
    bar_chart.add_data(bar_data, titles_from_data=True)
    bar_chart.set_categories(bar_cats)
    ws_dash.add_chart(bar_chart, "E18")

    # Chart 3: Scenario Annual Operating Profit Comparison BarChart
    sc_chart = BarChart()
    sc_chart.title = f"Scenario Comparison — Annual Operating Profit ({cur})"
    sc_chart.y_axis.title = cur
    sc_chart.x_axis.title = "Scenario"
    sc_chart.width = 16
    sc_chart.height = 9
    sc_data = Reference(ws_sc, min_col=7, min_row=1, max_row=4)
    sc_cats = Reference(ws_sc, min_col=1, min_row=2, max_row=4)
    sc_chart.add_data(sc_data, titles_from_data=True)
    sc_chart.set_categories(sc_cats)
    ws_dash.add_chart(sc_chart, "E34")

    _apply_print_and_freeze(ws_dash, "A2", landscape=True)

    # Auto-size columns reasonably across all 13 sheets
    for ws in wb.worksheets:
        for col in ws.columns:
            col_letter = col[0].column_letter
            max_len = 0
            for c in col:
                val_str = str(c.value or "")
                # Formula strings can be long; estimate displayed width sensibly
                disp_len = 16 if val_str.startswith("=") else len(val_str)
                if disp_len > max_len:
                    max_len = disp_len
            ws.column_dimensions[col_letter].width = min(46, max(13, max_len + 3))

    buf = io.BytesIO()
    wb.save(buf)
    data = buf.getvalue()
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
    return data
