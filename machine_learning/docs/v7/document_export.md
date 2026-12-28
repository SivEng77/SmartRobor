# SmartRobor AI V7 — Professional Document Export Architecture

## 1. Export Formats Supported (`src/v7/exports/`)

1. **A4 PDF Business Plan (`pdf_export.py`)**
   - Rendered via local Chromium Headless (`playwright` `channel="chrome"`) with Base64-embedded `@font-face` for **Noto Sans Khmer** (`web/assets/khmer.woff2`) and **Inter** (`web/assets/inter.woff2`).
   - Guarantees native HarfBuzz Khmer Unicode shaping (proper subscript consonants/coengs, vowel placement, zero tofu glyphs), branded Cover Page, Table of Contents, running page numbers (`Page X / Y`), inline SVG 12-month cash flow chart, 4-quadrant SWOT, 9-block BMC, and References/Limitations.
2. **Editable Microsoft Word (`docx_export.py`)**
   - Built with `python-docx 1.2.0` using proper Heading 0/1 styles, editable financial/SWOT/BMC/roadmap tables, OOXML footer `PAGE` fields, and `Khmer UI` complex-script font definitions (`w:cs`).
3. **13-Worksheet Formula-Driven Excel Financial Workbook (`xlsx_export.py`)**
   - Built with `openpyxl 3.1.5` containing all 13 worksheets: `Instructions`, `Business Profile`, `Assumptions`, `Startup Costs`, `Monthly Expenses`, `Products and Services`, `Revenue`, `Break-even`, `Cash Flow`, `Scenario Comparison`, `Stress Testing`, `Supplier Comparison`, and `Financial Dashboard` (with embedded LineChart & BarChart).
   - Yellow-shaded editable input cells vs teal/white live Excel formulas (`=SUM`, `=ROUND`, `=IF`, `=MAX`, `=MIN`, `=ROUNDUP`) plus a live cash-flow reconciliation check (`=ROUND(K13-(B2+J14),2)`).
   - **Formula-injection protection:** Every user-authored text cell passes through `sanitize_spreadsheet_cell()`, neutralizing leading `=`, `+`, `-`, `@`, `\t`, `\r`.
4. **Business Model Canvas (`pdf_export.py`)** — 2× Retina PNG and Landscape A4 PDF.
5. **Structured JSON (`json_export.py`)** — Complete project state, provenance, and calculation versions.

See `reports/v7/export_validation.md` for programmatic verification of the demonstration files under `outputs/smartrobor-v7/`.
