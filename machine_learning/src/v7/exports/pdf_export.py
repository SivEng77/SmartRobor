"""V7.1 Professional A4 PDF Business Plan, Business Model Canvas & SWOT (PDF / PNG) Exporter.

Upgrades over V7.0:
- Financial highlight KPI cards on Executive Summary & Financial Plan pages.
- Heading widow/orphan protection (`break-after: avoid; page-break-after: avoid`).
- Right-aligned numeric columns in financial tables, never overflowing page margins.
- Two labeled SVG charts: 12-Month Closing Cash Flow Line Chart + Startup Cost Bar Chart.
- High-DPI 4-Quadrant SWOT PNG exporter (`export_swot_png`).
- Embedded Noto Sans Khmer (web/assets/khmer.woff2) & Inter (web/assets/inter.woff2)
  rendered via Chromium HarfBuzz for 100% accurate Khmer script shaping.
"""

from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path

from src.directory import ROOT


def _require_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "PDF/PNG Chromium export requires the optional 'playwright' package (install requirements.txt)."
        ) from exc
    return sync_playwright
from src.v7.validation.schemas import CANVAS_BLOCKS, SECTION_KEYS

DOC_VERSION = "7.1.0"
MAX_EXPORT_BYTES = 25 * 1024 * 1024  # 25 MB safety limit


@lru_cache(1)
def _embedded_font_css() -> str:
    parts = []
    for family, fname in [("InterLocal", "inter.woff2"), ("KhmerLocal", "khmer.woff2")]:
        fp = ROOT / "web/assets" / fname
        if fp.exists():
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            parts.append(
                f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{b64}) format('woff2');font-weight:100 900;font-display:block;}}"
            )
    return "\n".join(parts)


@lru_cache(1)
def _logo_data_uri() -> str:
    fp = ROOT / "web/assets/logo.svg"
    if not fp.exists():
        return ""
    b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def _esc(val) -> str:
    return html.escape("" if val is None else str(val))


def _svg_cashflow_chart(financial: dict) -> str:
    if not financial or financial.get("status") != "COMPUTED":
        return ""
    base = [m["closing_cash"] for m in financial["scenarios"]["base"]["months"]]
    cons = [m["closing_cash"] for m in financial["scenarios"]["conservative"]["months"]]
    opt = [m["closing_cash"] for m in financial["scenarios"]["optimistic"]["months"]]
    all_vals = base + cons + opt + [0]
    lo, hi = min(all_vals), max(all_vals)
    span = max(1.0, hi - lo)
    w, h, pad_l, pad_r, pad_t, pad_b = 640, 220, 66, 20, 28, 32
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b

    def pts(series):
        return " ".join(
            f"{pad_l + i * pw / 11:.1f},{pad_t + ph * (1 - (v - lo) / span):.1f}"
            for i, v in enumerate(series)
        )

    y0 = pad_t + ph * (1 - (0 - lo) / span)
    zero_lbl = f'<text x="6" y="{y0 + 3:.1f}" font-size="9" fill="#64748b">0</text>' if lo < -1 else ""
    cur = _esc(financial.get("currency", "USD"))
    return f"""
    <div class="chart-card">
      <svg viewBox="0 0 {w} {h}" width="100%" style="display:block">
        <line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{h - pad_b}" stroke="#cbd5e1"/>
        <line x1="{pad_l}" y1="{y0:.1f}" x2="{w - pad_r}" y2="{y0:.1f}" stroke="#94a3b8" stroke-dasharray="4 3"/>
        <polyline fill="none" stroke="#d97706" stroke-width="2" points="{pts(cons)}"/>
        <polyline fill="none" stroke="#0f766e" stroke-width="2.8" points="{pts(base)}"/>
        <polyline fill="none" stroke="#2563eb" stroke-width="2" points="{pts(opt)}"/>
        <text x="{pad_l}" y="16" font-size="11" fill="#0f172a" font-weight="700">Figure 1: 12-Month Closing Cash Flow ({cur}) — Teal: Base | Amber: Conservative | Blue: Optimistic</text>
        <text x="6" y="{pad_t + 8}" font-size="9.5" fill="#475569">{hi:,.0f}</text>
        {zero_lbl}
        <text x="6" y="{h - pad_b}" font-size="9.5" fill="#475569">{lo:,.0f}</text>
        {"".join(f'<text x="{pad_l + i * pw / 11:.1f}" y="{h - 10}" text-anchor="middle" font-size="9" fill="#64748b">M{i+1}</text>' for i in range(12))}
      </svg>
    </div>"""


def _svg_startup_bar_chart(financial: dict) -> str:
    if not financial or financial.get("status") != "COMPUTED":
        return ""
    sb = financial.get("startup_breakdown") or {}
    items = [(k.replace("_", " ").title(), float(v or 0)) for k, v in sb.items() if float(v or 0) > 0]
    if not items:
        return ""
    hi = max(v for _, v in items)
    w, h, pad_l, pad_r, pad_t, pad_b = 640, 195, 145, 58, 28, 18
    pw = w - pad_l - pad_r
    bar_h = min(18, max(11, int((h - pad_t - pad_b) / max(1, len(items)) - 5)))
    cur = _esc(financial.get("currency", "USD"))
    rows_svg = []
    for i, (lbl, val) in enumerate(items[:8]):
        y = pad_t + i * (bar_h + 6)
        bw = max(2.0, (val / hi) * pw)
        rows_svg.append(
            f'<text x="{pad_l - 8}" y="{y + bar_h - 3}" text-anchor="end" font-size="9.5" fill="#334155">{_esc(lbl)}</text>'
            f'<rect x="{pad_l}" y="{y}" width="{bw:.1f}" height="{bar_h}" rx="3" fill="#0f766e"/>'
            f'<text x="{pad_l + bw + 6:.1f}" y="{y + bar_h - 3}" font-size="9" fill="#0f172a" font-weight="600">{val:,.0f}</text>'
        )
    return f"""
    <div class="chart-card">
      <svg viewBox="0 0 {w} {h}" width="100%" style="display:block">
        <text x="10" y="16" font-size="11" fill="#0f172a" font-weight="700">Figure 2: Startup Capital &amp; Working Capital Breakdown ({cur})</text>
        {"".join(rows_svg)}
      </svg>
    </div>"""


def _kpi_cards_html(fin: dict, cur: str, km: bool) -> str:
    if not fin or fin.get("status") != "COMPUTED":
        return ""
    cap = fin["capital_summary"]
    bm = fin["base_metrics"]
    base = fin["scenarios"]["base"]
    cards = [
        ("ដើមទុនចាប់ផ្តើម" if km else "Startup Investment", f"{cur} {cap['total_startup_investment']:,.2f}"),
        ("ទុនត្រូវការសរុប" if km else "Total Required Capital", f"{cur} {cap['total_required_capital']:,.2f}"),
        ("កង្វះដើមទុន" if km else "Funding Gap", f"{cur} {cap['funding_gap']:,.2f}"),
        ("ចំណុចរួចថ្លៃដើម/ខែ" if km else "Break-Even / Month", f"{cur} {bm['break_even_revenue']:,.2f}" if bm["break_even_revenue"] is not None else "N/A"),
        ("ប្រាក់ចំណេញប្រតិបត្តិការ (Base)" if km else "Base Operating Profit (12m)", f"{cur} {base['annual_operating_profit']:,.2f}"),
        ("សាច់ប្រាក់ចុងខែទី១២" if km else "Month-12 Closing Cash", f"{cur} {base['ending_cash_month_12']:,.2f}"),
    ]
    return "<div class='kpi-grid'>" + "".join(
        f"<div class='kpi-card'><div class='kpi-lbl'>{_esc(lbl)}</div><div class='kpi-val'>{_esc(val)}</div></div>"
        for lbl, val in cards
    ) + "</div>"


def _render_plan_html(project: dict, lang: str) -> str:
    km = lang == "km"
    d = project["data"]
    plan = project.get("plan") or {}
    sections = plan.get("sections") or {}
    fin = project.get("financial") or {}
    swot = project.get("swot") or {}
    canvas = project.get("canvas") or {}
    roadmap = project.get("roadmap") or {}
    cur = d.get("currency", "USD")
    logo = _logo_data_uri()
    gen_date = (plan.get("generated_at") or "")[:10] or "2026-12-24"

    toc_rows = "".join(
        f"<li>{_esc(sections[k]['title_km' if km else 'title_en'] if k in sections else k)}</li>"
        for k in SECTION_KEYS
    )

    body_blocks = []
    for k in SECTION_KEYS:
        if k == "cover_page":
            continue
        sec = sections.get(k, {})
        title = sec.get("title_km" if km else "title_en") or sec.get("title") or k
        narr = sec.get("narrative", "")
        extra_html = ""

        if k == "executive_summary" and fin.get("status") == "COMPUTED":
            extra_html = _kpi_cards_html(fin, cur, km)

        elif k == "swot_analysis" and swot:
            quads = [
                ("Strengths / ចំណុចខ្លាំង", "strengths", "#ecfdf5", "#059669"),
                ("Weaknesses / ចំណុចខ្សោយ", "weaknesses", "#fef2f2", "#dc2626"),
                ("Opportunities / ឱកាស", "opportunities", "#eff6ff", "#0284c7"),
                ("Threats / ឧបសគ្គ", "threats", "#fffbeb", "#d97706"),
            ]
            extra_html = "<div class='swot-grid'>" + "".join(
                f"<div class='swot-box' style='background:{bg};border-top:3px solid {accent}'><h4>{_esc(lbl)}</h4><ul>"
                + "".join(
                    f"<li><strong>{_esc(it['description'])}</strong> <span class='tag'>{_esc(it['verification_status'])}</span><br><small>{_esc(it['suggested_action'])}</small></li>"
                    for it in swot.get(qkey, [])
                )
                + "</ul></div>"
                for lbl, qkey, bg, accent in quads
            ) + "</div>"

        elif k == "business_model_canvas" and canvas:
            blks = canvas.get("blocks", {})
            extra_html = "<div class='bmc-mini'>" + "".join(
                f"<div class='bmc-cell'><h4>{_esc(bk.replace('_', ' ').title())}</h4><ul>"
                + "".join(f"<li>{_esc(it['text'])}</li>" for it in blks.get(bk, []))
                + "</ul></div>"
                for bk in CANVAS_BLOCKS
            ) + "</div>"

        elif k == "financial_plan" and fin.get("status") == "COMPUTED":
            cap = fin["capital_summary"]
            bm = fin["base_metrics"]
            months = fin["scenarios"]["base"]["months"]
            extra_html = f"""
            {_kpi_cards_html(fin, cur, km)}
            <table class='tbl'><thead><tr><th>Metric</th><th class='num'>Value ({_esc(cur)})</th></tr></thead><tbody>
              <tr><td>Investment Budget</td><td class='num'>{cap['investment_budget']:,.2f}</td></tr>
              <tr><td>Protected Emergency Reserve</td><td class='num'>{cap['emergency_reserve_protected']:,.2f}</td></tr>
              <tr><td>Available Investment Capital</td><td class='num'>{cap['available_investment_capital']:,.2f}</td></tr>
              <tr><td>Total Startup Investment</td><td class='num'>{cap['total_startup_investment']:,.2f}</td></tr>
              <tr><td>Working Capital ({cap['working_capital_months']}m)</td><td class='num'>{cap['working_capital_reserve']:,.2f}</td></tr>
              <tr><td><strong>Total Required Capital</strong></td><td class='num'><strong>{cap['total_required_capital']:,.2f}</strong></td></tr>
              <tr><td>Funding Gap</td><td class='num'>{cap['funding_gap']:,.2f}</td></tr>
              <tr><td>Break-Even Revenue / Month</td><td class='num'>{f"{bm['break_even_revenue']:,.2f}" if bm['break_even_revenue'] is not None else 'N/A'}</td></tr>
            </tbody></table>
            {_svg_startup_bar_chart(fin)}
            {_svg_cashflow_chart(fin)}
            <table class='tbl compact'><thead><tr><th>Month</th><th class='num'>Opening</th><th class='num'>Revenue</th><th class='num'>COGS</th><th class='num'>OpEx</th><th class='num'>Op. Profit</th><th class='num'>Closing</th></tr></thead><tbody>
              {"".join(f"<tr><td>{_esc(m['month'])}</td><td class='num'>{m['opening_cash']:,.2f}</td><td class='num'>{m['revenue']:,.2f}</td><td class='num'>{m['cogs']:,.2f}</td><td class='num'>{m['operating_expenses']:,.2f}</td><td class='num'>{m['operating_profit']:,.2f}</td><td class='num'><strong>{m['closing_cash']:,.2f}</strong></td></tr>" for m in months)}
            </tbody></table>"""

        elif k == "implementation_roadmap" and roadmap:
            extra_html = "<table class='tbl compact'><thead><tr><th>Phase</th><th>Task</th><th>Priority</th><th>Status</th></tr></thead><tbody>" + "".join(
                f"<tr><td>{_esc(t['phase'])}</td><td>{_esc(t['title'])}</td><td>{_esc(t['priority'])}</td><td>{'Done' if t['completed'] else 'Pending'}</td></tr>"
                for t in roadmap.get("tasks", [])
            ) + "</tbody></table>"

        elif k == "references_assumptions":
            refs = sec.get("structured", {})
            extra_html = (
                "<ul>"
                + "".join(f"<li>{_esc(s)}</li>" for s in refs.get("data_sources", []))
                + "</ul><div class='warn'><strong>Limitations &amp; Disclaimer:</strong> "
                + _esc(" | ".join(refs.get("model_limitations", [])))
                + "</div>"
            )

        meta_line = f"<div class='meta'>Provider: {_esc(sec.get('provider', 'deterministic'))} · Mode: {_esc(sec.get('generation_mode', 'deterministic_fallback'))}</div>"
        body_blocks.append(f"<section class='sec'><h2>{_esc(title)}</h2><p class='narr'>{_esc(narr)}</p>{extra_html}{meta_line}</section>")

    cover_sub = (
        f"ផែនការអាជីវកម្ម · {d['business_category']} · {d['province']}"
        if km
        else f"Structured Business Plan · {d['business_category']} · {d['province']}, Cambodia"
    )
    return f"""<!doctype html><html lang="{_esc(lang)}"><head><meta charset="utf-8"><style>
    {_embedded_font_css()}
    @page {{ size: A4; margin: 16mm 15mm 18mm 15mm; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'InterLocal', 'KhmerLocal', 'Khmer UI', sans-serif; color: #0f172a; font-size: 10pt; line-height: 1.65; margin: 0; }}
    .cover {{ page-break-after: always; min-height: 245mm; display: flex; flex-direction: column; justify-content: space-between; border: 2px solid #0f766e; border-radius: 14px; padding: 26mm 18mm; background: linear-gradient(180deg, #f0fdfa 0%, #ffffff 42%); }}
    .brand {{ display: flex; align-items: center; gap: 12px; color: #0f766e; font-weight: 700; font-size: 14pt; }}
    .brand img {{ width: 34px; height: 34px; }}
    .cover h1 {{ font-size: 25pt; color: #0f172a; margin: 14px 0 8px; line-height: 1.25; }}
    .cover .sub {{ font-size: 12pt; color: #475569; }}
    .cover-meta {{ border-top: 1.5px solid #99f6e4; padding-top: 14px; font-size: 9.5pt; color: #334155; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
    .toc {{ page-break-after: always; }}
    .toc ul {{ columns: 2; column-gap: 24px; padding-left: 4px; list-style: none; }}
    .toc li {{ margin-bottom: 8px; font-size: 10pt; }}
    .sec {{ margin-bottom: 16px; }}
    h2 {{ color: #0f766e; font-size: 13pt; border-bottom: 1.5px solid #99f6e4; padding-bottom: 4px; margin: 14px 0 8px; break-after: avoid; page-break-after: avoid; }}
    h4 {{ margin: 0 0 6px; font-size: 9.8pt; color: #0f172a; break-after: avoid; }}
    .narr {{ white-space: pre-wrap; margin: 6px 0 10px; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 10px 0 12px; break-inside: avoid; }}
    .kpi-card {{ background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 8px; padding: 8px 10px; }}
    .kpi-lbl {{ font-size: 8pt; color: #475569; margin-bottom: 2px; }}
    .kpi-val {{ font-size: 11pt; font-weight: 700; color: #0f766e; }}
    .chart-card {{ border: 1px solid #e2e8f0; border-radius: 8px; background: #fff; padding: 6px; margin: 10px 0; break-inside: avoid; }}
    .tbl {{ width: 100%; border-collapse: collapse; margin: 8px 0; font-size: 8.8pt; table-layout: fixed; word-wrap: break-word; }}
    .tbl.compact {{ font-size: 8pt; }}
    .tbl th, .tbl td {{ border: 1px solid #cbd5e1; padding: 5px 6px; text-align: left; }}
    .tbl th.num, .tbl td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .tbl th {{ background: #f0fdfa; color: #0f766e; font-weight: 600; }}
    .tbl tr {{ break-inside: avoid; }}
    .swot-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    .swot-box {{ border: 1px solid #cbd5e1; border-radius: 8px; padding: 9px; font-size: 8.8pt; break-inside: avoid; }}
    .swot-box ul, .bmc-cell ul {{ margin: 0; padding-left: 15px; }}
    .tag {{ display: inline-block; background: #e2e8f0; padding: 1px 5px; border-radius: 4px; font-size: 7.2pt; }}
    .bmc-mini {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
    .bmc-cell {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px; font-size: 8.3pt; background: #f8fafc; break-inside: avoid; }}
    .warn {{ background: #fef3c7; border: 1px solid #fcd34d; padding: 9px 12px; border-radius: 8px; font-size: 8.8pt; margin-top: 8px; break-inside: avoid; }}
    .meta {{ font-size: 7.8pt; color: #64748b; margin-top: 5px; }}
    </style></head><body>
    <div class="cover">
      <div class="brand">{f'<img src="{logo}" alt="">' if logo else ''}<span>SmartRobor AI · V{DOC_VERSION}</span></div>
      <div>
        <div style="color:#0f766e;font-weight:700;letter-spacing:0.06em;font-size:10pt">{'ផែនការអាជីវកម្ម' if km else 'BUSINESS PLAN REPORT'}</div>
        <h1>{_esc(d['business_name'])}</h1>
        <div class="sub">{_esc(cover_sub)}</div>
      </div>
      <div class="cover-meta">
        <div><strong>Project:</strong> {_esc(d['project_name'])}</div>
        <div><strong>Document Version:</strong> V{project['version']} (Engine V{DOC_VERSION})</div>
        <div><strong>Location:</strong> {_esc(d['province'])}, Cambodia</div>
        <div><strong>Generated Date:</strong> {_esc(gen_date)}</div>
        <div style="grid-column:span 2;color:#64748b;font-size:8.6pt">Disclaimer: Deterministic screening scenarios from user/simulated inputs. Not independently validated investment advice or profitability prediction.</div>
      </div>
    </div>
    <div class="toc">
      <h2>{'មាតិកា' if km else 'Table of Contents'}</h2>
      <ul>{toc_rows}</ul>
    </div>
    {"".join(body_blocks)}
    </body></html>"""


def _render_canvas_html(project: dict, lang: str) -> str:
    d = project["data"]
    canvas = project.get("canvas") or {}
    blks = canvas.get("blocks") or {}
    titles = {
        "key_partners": ("Key Partners", "ដៃគូសំខាន់ៗ"),
        "key_activities": ("Key Activities", "សកម្មភាពសំខាន់ៗ"),
        "key_resources": ("Key Resources", "ធនធានសំខាន់ៗ"),
        "value_propositions": ("Value Propositions", "គុណតម្លៃស្នូល"),
        "customer_relationships": ("Customer Relationships", "ទំនាក់ទំនងអតិថិជន"),
        "channels": ("Channels", "បណ្តាញចែកចាយ"),
        "customer_segments": ("Customer Segments", "ក្រុមអតិថិជនគោលដៅ"),
        "cost_structure": ("Cost Structure", "រចនាសម្ព័ន្ធចំណាយ"),
        "revenue_streams": ("Revenue Streams", "ប្រភពចំណូល"),
    }

    def box(key: str, area: str) -> str:
        en, kh = titles[key]
        lbl = f"{kh} · {en}" if lang == "km" else f"{en} · {kh}"
        items = blks.get(key, [])
        lis = "".join(
            f"<li>{_esc(it['text'])}{' <span class=\"flag\">Confirm</span>' if it.get('needs_confirmation') else ''}</li>"
            for it in items
        )
        return f"<div class='cell' style='grid-area:{area}'><h3>{_esc(lbl)}</h3><ul>{lis or '<li>—</li>'}</ul></div>"

    return f"""<!doctype html><html lang="{_esc(lang)}"><head><meta charset="utf-8"><style>
    {_embedded_font_css()}
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'InterLocal', 'KhmerLocal', 'Khmer UI', sans-serif; margin: 0; padding: 18px; background: #f8fafc; color: #0f172a; }}
    header {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 12px; }}
    header h1 {{ margin: 0; font-size: 19px; color: #0f766e; }}
    header small {{ color: #475569; font-size: 12px; }}
    .board {{ display: grid; grid-template-columns: repeat(10, 1fr); grid-template-rows: 215px 215px 170px; gap: 8px;
      grid-template-areas:
        "kp kp ka ka vp vp cr cr cs cs"
        "kp kp kr kr vp vp ch ch cs cs"
        "co co co co co rv rv rv rv rv"; }}
    .cell {{ background: #fff; border: 1.5px solid #cbd5e1; border-radius: 10px; padding: 10px 12px; overflow: hidden; }}
    .cell h3 {{ margin: 0 0 6px; font-size: 11.5px; color: #0f766e; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; }}
    .cell ul {{ margin: 0; padding-left: 15px; font-size: 10.5px; line-height: 1.48; }}
    .cell li {{ margin-bottom: 4px; }}
    .flag {{ background: #fef3c7; color: #92400e; font-size: 8.5px; padding: 1px 4px; border-radius: 4px; font-weight: 600; }}
    </style></head><body>
    <header><h1>Business Model Canvas — {_esc(d['business_name'])}</h1><small>{_esc(d['province'])} · SmartRobor AI V{DOC_VERSION}</small></header>
    <div class="board">
      {box('key_partners', 'kp')}{box('key_activities', 'ka')}{box('key_resources', 'kr')}
      {box('value_propositions', 'vp')}{box('customer_relationships', 'cr')}{box('channels', 'ch')}
      {box('customer_segments', 'cs')}{box('cost_structure', 'co')}{box('revenue_streams', 'rv')}
    </div>
    </body></html>"""


def _render_swot_html(project: dict, lang: str) -> str:
    d = project["data"]
    swot = project.get("swot") or {}
    quads = [
        ("Strengths · ចំណុចខ្លាំង", "strengths", "#ecfdf5", "#059669"),
        ("Weaknesses · ចំណុចខ្សោយ", "weaknesses", "#fef2f2", "#dc2626"),
        ("Opportunities · ឱកាស", "opportunities", "#eff6ff", "#0284c7"),
        ("Threats · ឧបសគ្គ", "threats", "#fffbeb", "#d97706"),
    ]
    blocks = []
    for title, key, bg, accent in quads:
        items = swot.get(key, [])
        cards = "".join(
            f"<div class='item'><div class='top'><strong>{_esc(it['description'])}</strong><span class='badge'>{_esc(it['verification_status'])}</span></div>"
            f"<div class='rsn'>{_esc(it['reason'])}</div>"
            f"<div class='act'><strong>Action:</strong> {_esc(it['suggested_action'])}</div></div>"
            for it in items
        )
        blocks.append(f"<section class='quad' style='background:{bg};border-top:5px solid {accent}'><h2>{_esc(title)}</h2>{cards or '<p>—</p>'}</section>")

    return f"""<!doctype html><html lang="{_esc(lang)}"><head><meta charset="utf-8"><style>
    {_embedded_font_css()}
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'InterLocal', 'KhmerLocal', 'Khmer UI', sans-serif; margin: 0; padding: 20px; background: #f8fafc; color: #0f172a; }}
    header {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 14px; }}
    header h1 {{ margin: 0; font-size: 20px; color: #0f766e; }}
    header small {{ color: #475569; font-size: 12px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
    .quad {{ border: 1px solid #cbd5e1; border-radius: 12px; padding: 14px; }}
    .quad h2 {{ margin: 0 0 10px; font-size: 14px; color: #0f172a; }}
    .item {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 9px 11px; margin-bottom: 8px; font-size: 11px; }}
    .top {{ display: flex; justify-content: space-between; gap: 8px; margin-bottom: 4px; }}
    .badge {{ background: #e2e8f0; color: #334155; font-size: 9px; padding: 1px 6px; border-radius: 4px; white-space: nowrap; height: fit-content; }}
    .rsn {{ color: #475569; margin-bottom: 3px; }}
    .act {{ color: #0f766e; }}
    </style></head><body>
    <header><h1>SWOT Analysis — {_esc(d['business_name'])}</h1><small>{_esc(d['province'])} · SmartRobor AI V{DOC_VERSION} · Evidence vs Hypothesis Labeled</small></header>
    <div class="grid">{"".join(blocks)}</div>
    </body></html>"""


def export_business_plan_pdf(project: dict, lang: str | None = None, out_path: Path | None = None) -> bytes:
    """Render A4 PDF Business Plan with Khmer HarfBuzz shaping and page numbers via Chromium."""
    use_lang = lang or project["data"].get("preferred_language", "en")
    html_str = _render_plan_html(project, use_lang)
    sync_playwright = _require_playwright()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.set_content(html_str, wait_until="load")
        pdf_bytes = page.pdf(
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template="<div></div>",
            footer_template=(
                f"<div style='font-family:Segoe UI,Arial,sans-serif;font-size:8px;color:#64748b;width:100%;padding:0 15mm;display:flex;justify-content:space-between;'>"
                f"<span>SmartRobor AI V{DOC_VERSION} · Research &amp; Planning Draft</span>"
                f"<span>Page <span class='pageNumber'></span> / <span class='totalPages'></span></span></div>"
            ),
            margin={"top": "15mm", "bottom": "16mm", "left": "14mm", "right": "14mm"},
        )
        browser.close()
    if len(pdf_bytes) > MAX_EXPORT_BYTES:
        raise ValueError("Exported PDF exceeded maximum allowed size")
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(pdf_bytes)
    return pdf_bytes


def export_canvas_document(project: dict, fmt: str = "png", lang: str | None = None, out_path: Path | None = None) -> bytes:
    """Export 9-block Business Model Canvas as high-DPI PNG or landscape A4 PDF."""
    use_lang = lang or project["data"].get("preferred_language", "en")
    html_str = _render_canvas_html(project, use_lang)
    sync_playwright = _require_playwright()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 740}, device_scale_factor=2)
        page = context.new_page()
        page.set_content(html_str, wait_until="load")
        if fmt == "pdf":
            data = page.pdf(format="A4", landscape=True, print_background=True)
        else:
            data = page.screenshot(full_page=True, type="png")
        context.close()
        browser.close()
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
    return data


def export_swot_png(project: dict, lang: str | None = None, out_path: Path | None = None) -> bytes:
    """Export 4-quadrant personalized SWOT visualization as high-DPI PNG."""
    use_lang = lang or project["data"].get("preferred_language", "en")
    html_str = _render_swot_html(project, use_lang)
    sync_playwright = _require_playwright()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": 1360, "height": 820}, device_scale_factor=2)
        page = context.new_page()
        page.set_content(html_str, wait_until="load")
        data = page.screenshot(full_page=True, type="png")
        context.close()
        browser.close()
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
    return data
