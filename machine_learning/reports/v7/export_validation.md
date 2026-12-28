# SmartRobor AI V7 — Export Document Verification Report

**Verified Date:** 2026-12-24  
**Output Directory:** `outputs/smartrobor-v7/` (Hypothetical Demonstration Data)

| File | Bytes | Verification Checks | Status |
|---|---:|---|---|
| `coffee_shop_business_plan_en.pdf` | 640,206 | 8 A4 pages, Chromium HarfBuzz render, embedded Inter+Khmer fonts, SVG cash flow chart | **VERIFIED** |
| `coffee_shop_business_plan_km.pdf` | 841,858 | 8 A4 pages, Khmer Unicode text extracted (`True`), embedded Noto Sans Khmer (`khmer.woff2`), 0 blank pages | **VERIFIED** |
| `coffee_shop_business_plan_en.docx` | 41,787 | 37 paragraphs, 4 editable tables, page numbering footer | **VERIFIED** |
| `coffee_shop_business_plan_km.docx` | 42,391 | 37 paragraphs, 4 editable tables, `Khmer UI` complex-script font tags | **VERIFIED** |
| `coffee_shop_financial_projection.xlsx` | 20,475 | 13 worksheets (all 13 required), **240 live Excel formulas**, 2 embedded charts, formula-injection guard verified | **VERIFIED** |
| `business_model_canvas.png` | 224,182 | `2800 × 1440 px` (2× Retina), 9-block Osterwalder grid with bilingual headers | **VERIFIED** |
