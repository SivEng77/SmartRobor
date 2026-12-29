# SmartRobor AI V7 — Interactive Business Model Canvas

## 1. Nine Standard Blocks

SmartRobor AI V7 implements all nine Osterwalder Business Model Canvas blocks (`src/v7/strategy/canvas.py`):
1. **Key Partners** (`key_partners`)
2. **Key Activities** (`key_activities`)
3. **Key Resources** (`key_resources`)
4. **Value Propositions** (`value_propositions`)
5. **Customer Relationships** (`customer_relationships`)
6. **Channels** (`channels`)
7. **Customer Segments** (`customer_segments`)
8. **Cost Structure** (`cost_structure`)
9. **Revenue Streams** (`revenue_streams`)

## 2. Provenance & Confirmation Tracking

Each canvas item stores `{id, text, source, needs_confirmation}` where `source` distinguishes `"user"`, `"observed_evidence"` (linked directly to computed startup & monthly fixed totals), and `"ai_suggestion"`. Planning hypotheses default to `needs_confirmation: true` and display an explicit **Confirm** badge in both the UI and exported PNG/PDF canvases.

## 3. Visual Layout & Export

- **Desktop:** Standard 10-column Osterwalder 9-block CSS grid.
- **Mobile (`<= 960px`):** Clean single-column stacked cards with zero horizontal overflow.
- **Exports (`POST /api/v7/projects/{id}/export/canvas`):** High-DPI 2× Retina **PNG** (`2800 × 1250+ px`) and landscape A4 **PDF** rendered via Chromium HarfBuzz with embedded Noto Sans Khmer (`web/assets/khmer.woff2`).
