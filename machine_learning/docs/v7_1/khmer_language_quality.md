# SmartRobor AI V7.1 — Khmer Business Language Quality

## 1. Bilingual Business Terminology Dictionary (`src/v7_1/khmer_terminology.py`)

Exposed via `GET /api/v7_1/khmer/glossary`, V7.1 enforces 28 standardized English–Khmer fintech and SME terms across templates, prompts, and exports, including:

| English Term | Standardized Khmer Term | Category |
|---|---|---|
| Startup Capital | ដើមទុនចាប់ផ្តើម | Finance |
| Working Capital | ដើមទុនបង្វិល | Finance |
| Emergency Reserve | ប្រាក់បម្រុងសម្រាប់គ្រាអាសន្ន | Finance |
| Revenue | ចំណូលពីការលក់ | Finance |
| Operating Expenses | ចំណាយប្រតិបត្តិការ | Finance |
| Operating Profit | ប្រាក់ចំណេញពីប្រតិបត្តិការ | Finance |
| Cash Flow | លំហូរសាច់ប្រាក់ | Finance |
| Break-even Point | ចំណុចរួចថ្លៃដើម | Finance |
| Target Customers | អតិថិជនគោលដៅ | Market |
| Market Research | ការស្រាវជ្រាវទីផ្សារ | Market |
| Business Plan | ផែនការអាជីវកម្ម | Planning |

## 2. Automated Khmer Output Guardrails

Every LLM-generated Khmer or English narrative passes `validate_language_output()` before acceptance; violations safely fall back to deterministic Khmer/English drafts:
1. **Unrelated script block:** Rejects Chinese/CJK, Japanese, Korean, Cyrillic, or Arabic characters.
2. **Repeated paragraph block:** Detects duplicated paragraphs (`>= 30 chars`).
3. **Question echo block:** Prevents repeating the user's prompt verbatim.
4. **Khmer script integrity:** Requires authentic Khmer Unicode characters (`\u1780-\u17FF`), flags malformed coeng (`\u17D2`) sequences or replacement characters (`\uFFFD`), and prevents excessive English paragraphs inside Khmer responses.
5. **Hallucinated money & claim block:** Rejects invented USD/KHR numbers outside the deterministic whitelist and rejects profitability guarantees (`guaranteed profit`, `ធានាថា.*ចំណេញ`).

## 3. 100 Bilingual Evaluation Scenarios & Independent Human Review

- `build_100_bilingual_scenarios()` provides 50 Khmer + 50 English evaluation prompts spanning 10 Cambodian business types and 10 provinces.
- `reports/v7_1/v7_1_khmer_human_evaluation_form.xlsx` provides a **blank** independent native-speaker evaluation workbook (Grammar, Natural Vocabulary, Financial Terminology Accuracy, Script Purity, Entrepreneur Clarity). No human ratings are fabricated.
