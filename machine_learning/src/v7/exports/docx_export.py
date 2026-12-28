"""V7.1 Editable Microsoft Word (.docx) Business Plan Exporter with A4 Layout, Teal Styling & Khmer Typography."""

from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor

from src.v7.validation.schemas import CANVAS_BLOCKS, SECTION_KEYS

DOC_VERSION = "7.1.0"


def _set_khmer_font(run, font_name: str = "Khmer UI", size_pt: float = 10.5):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), "Calibri")
    rfonts.set(qn("w:hAnsi"), "Calibri")
    rfonts.set(qn("w:cs"), font_name)


def _shade_cell(cell, hex_fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_fill}"/>')
    tc_pr.append(shd)


def _write_cell(cell, text: str, *, bold: bool = False, size_pt: float = 9.5, header: bool = False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(str(text))
    run.bold = bold or header
    if header:
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _shade_cell(cell, "0F766E")
    _set_khmer_font(run, size_pt=size_pt)


def _add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = 2  # Right align
    r1 = p.add_run(f"SmartRobor AI V{DOC_VERSION} · Page ")
    _set_khmer_font(r1, size_pt=8.5)
    fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
    p._p.append(fld)


def export_business_plan_docx(project: dict, lang: str | None = None, out_path: Path | None = None) -> bytes:
    """Create an editable A4 .docx business plan with styled headers, tables, page numbers & Khmer typography."""
    use_lang = lang or project["data"].get("preferred_language", "en")
    km = use_lang == "km"
    d = project["data"]
    plan = project.get("plan") or {}
    sections = plan.get("sections") or {}
    fin = project.get("financial") or {}
    swot = project.get("swot") or {}
    canvas = project.get("canvas") or {}
    roadmap = project.get("roadmap") or {}

    doc = Document()
    # Explicit A4 paper & balanced margins
    sec0 = doc.sections[0]
    sec0.page_width = Mm(210)
    sec0.page_height = Mm(297)
    sec0.top_margin = Mm(20)
    sec0.bottom_margin = Mm(20)
    sec0.left_margin = Mm(18)
    sec0.right_margin = Mm(18)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Khmer UI" if km else "Calibri"
    normal_style.font.size = Pt(10.5)
    _add_page_number_footer(sec0)

    # Cover Page
    h_brand = doc.add_paragraph()
    rb = h_brand.add_run(f"SmartRobor AI V{DOC_VERSION} — {'ផែនការអាជីវកម្ម' if km else 'Structured Business Plan'}")
    rb.bold = True
    rb.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)
    _set_khmer_font(rb, size_pt=13)

    title_p = doc.add_heading(d["business_name"], level=0)
    for r in title_p.runs:
        _set_khmer_font(r, size_pt=24)

    sub_p = doc.add_paragraph()
    rs = sub_p.add_run(
        f"Project: {d['project_name']} | Category: {d['business_category']} | Location: {d['province']}, Cambodia | Version: V{project['version']}"
    )
    _set_khmer_font(rs, size_pt=10.5)

    disc_p = doc.add_paragraph()
    rd = disc_p.add_run(
        "Notice: Financial figures are deterministic scenarios from user-provided or simulated inputs — NOT independently verified forecasts or profitability predictions."
    )
    rd.italic = True
    _set_khmer_font(rd, size_pt=9.5)
    doc.add_page_break()

    # Table of Contents overview
    toc_h = doc.add_heading("មាតិកា" if km else "Table of Contents", level=1)
    for r in toc_h.runs:
        r.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)
        _set_khmer_font(r, size_pt=14)
    for key in SECTION_KEYS:
        sec_t = sections.get(key, {}).get("title_km" if km else "title_en") or key
        tp = doc.add_paragraph(style="List Bullet")
        tr = tp.add_run(sec_t)
        _set_khmer_font(tr, size_pt=10)
    doc.add_page_break()

    # Sections 2..17
    for key in SECTION_KEYS:
        if key == "cover_page":
            continue
        sec = sections.get(key, {})
        heading = sec.get("title_km" if km else "title_en") or sec.get("title") or key
        h = doc.add_heading(heading, level=1)
        h.paragraph_format.keep_with_next = True  # Prevents orphaned headings at page bottom
        for r in h.runs:
            r.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)
            _set_khmer_font(r, size_pt=13.5)

        p = doc.add_paragraph()
        rn = p.add_run(sec.get("narrative", ""))
        _set_khmer_font(rn, size_pt=10.5)

        if key == "financial_plan" and fin.get("status") == "COMPUTED":
            cap = fin["capital_summary"]
            bm = fin["base_metrics"]
            tbl = doc.add_table(rows=1, cols=2)
            tbl.style = "Table Grid"
            _write_cell(tbl.rows[0].cells[0], "Financial Metric", header=True)
            _write_cell(tbl.rows[0].cells[1], f"Value ({fin['currency']})", header=True)
            for lbl, val in [
                ("Investment Budget", f"{cap['investment_budget']:,.2f}"),
                ("Protected Emergency Reserve", f"{cap['emergency_reserve_protected']:,.2f}"),
                ("Available Investment Capital", f"{cap['available_investment_capital']:,.2f}"),
                ("Total Startup Investment", f"{cap['total_startup_investment']:,.2f}"),
                ("Working Capital Reserve", f"{cap['working_capital_reserve']:,.2f}"),
                ("Total Required Capital", f"{cap['total_required_capital']:,.2f}"),
                ("Funding Gap", f"{cap['funding_gap']:,.2f}"),
                ("Break-Even Monthly Revenue", f"{bm['break_even_revenue']:,.2f}" if bm["break_even_revenue"] is not None else "N/A"),
                ("Base Annual Revenue", f"{fin['scenarios']['base']['annual_revenue']:,.2f}"),
                ("Base Annual Operating Profit", f"{fin['scenarios']['base']['annual_operating_profit']:,.2f}"),
                ("Month-12 Closing Cash", f"{fin['scenarios']['base']['ending_cash_month_12']:,.2f}"),
            ]:
                rc = tbl.add_row().cells
                _write_cell(rc[0], lbl)
                _write_cell(rc[1], val, bold=(lbl == "Total Required Capital"))

        elif key == "swot_analysis" and swot:
            tbl = doc.add_table(rows=1, cols=4)
            tbl.style = "Table Grid"
            for i, col in enumerate(["Quadrant", "Description", "Status", "Suggested Action"]):
                _write_cell(tbl.rows[0].cells[i], col, header=True)
            for qname in ("strengths", "weaknesses", "opportunities", "threats"):
                for it in swot.get(qname, []):
                    rc = tbl.add_row().cells
                    _write_cell(rc[0], qname.capitalize(), bold=True)
                    _write_cell(rc[1], it["description"])
                    _write_cell(rc[2], it["verification_status"])
                    _write_cell(rc[3], it["suggested_action"])

        elif key == "business_model_canvas" and canvas:
            tbl = doc.add_table(rows=1, cols=2)
            tbl.style = "Table Grid"
            _write_cell(tbl.rows[0].cells[0], "BMC Block", header=True)
            _write_cell(tbl.rows[0].cells[1], "Items", header=True)
            for bk in CANVAS_BLOCKS:
                rc = tbl.add_row().cells
                _write_cell(rc[0], bk.replace("_", " ").title(), bold=True)
                _write_cell(rc[1], "; ".join(it["text"] for it in canvas.get("blocks", {}).get(bk, [])))

        elif key == "implementation_roadmap" and roadmap:
            tbl = doc.add_table(rows=1, cols=4)
            tbl.style = "Table Grid"
            for i, col in enumerate(["Phase", "Task", "Priority", "Completed"]):
                _write_cell(tbl.rows[0].cells[i], col, header=True)
            for t in roadmap.get("tasks", []):
                rc = tbl.add_row().cells
                _write_cell(rc[0], t["phase"])
                _write_cell(rc[1], t["title"])
                _write_cell(rc[2], t["priority"])
                _write_cell(rc[3], "Yes" if t["completed"] else "No")

    buf = io.BytesIO()
    doc.save(buf)
    data = buf.getvalue()
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
    return data
