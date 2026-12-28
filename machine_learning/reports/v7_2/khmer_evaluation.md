# SmartRobor AI V7.2 — Khmer & Mixed-Language Evaluation Report

## 1. Automated 10-Turn Conversational Benchmark (V7.1 vs V7.2)

Evaluated directly against all 10 mandatory Phase 5 Khmer conversational inputs (`tests/test_v72.py` & Notebook 134):

| Turn | User Khmer Input | V7.1 Result | V7.2 Verified Result |
|---:|---|---|---|
| 1 | ខ្ញុំមានលុយ ៥០០០ ដុល្លារ នៅបាត់ដំបង តើគួររកស៊ីអ្វីល្អ? | Pass (`5000 USD`, `Battambang`) | **Pass** (`5000 USD`, `Battambang`, 3 recs) |
| 2 | ខ្ញុំចង់ទុកលុយ ១០០០ ដុល្លារសម្រាប់បន្ទាន់ | **FAIL** (overwrote budget=1000) | **Pass** (`reserve=1000`, budget preserved at `5000`, avail=`4000`) |
| 3 | សូមណែនាំតែ ៣ មុខបានហើយ | **FAIL** (`count=None`) | **Pass** (`requested_count=3`, `returned_count=3`) |
| 4 | បើខ្ញុំប្ដូរទៅសៀមរាបវិញ? | Pass (`Siem Reap`) | **Pass** (`province=Siem Reap`, geo cleared, budget/reserve kept) |
| 5 | ខ្ញុំអត់ចេះធ្វើម្ហូបទេ | **FAIL** (added `cooking` as positive skill!) | **Pass** (`lacked_skills=['cooking']`, excluded `restaurant` & `fast_food`, preserved `cafe`) |
| 6 | ខ្ញុំមានផ្ទះផ្ទាល់ខ្លួន មិនបាច់ជួលទេ | Pass (`premises=own`) | **Pass** (`premises=own`, `cafe`/`clothes`/`convenience` eligible) |
| 7 | ខ្ញុំចង់បានចំណូល ៥០០ ដុល្លារក្នុងមួយខែ | **FAIL** (overwrote budget=500) | **Pass** (`expected_monthly_income=500`, budget preserved at `5000`) |
| 8 | ប្រៀបធៀបមុខរបរទី១ និងទី៣ | **FAIL** (lost `[1, 3]`) | **Pass** (`compare_indices=[1, 3]`, compares actual #1 & #3) |
| 9 | បើខ្ញុំមានត្រឹមតែ ២ លានរៀលវិញ? | **FAIL** (dropped `2,000,000`) | **Pass** (`investment_budget=2000000`, `currency=KHR`) |
| 10 | ជួយធ្វើផែនការអាជីវកម្មឱ្យខ្ញុំមួយ | **FAIL** (`intent=recommend`) | **Pass** (`primary_intent=create_business_plan` + handoff payload) |
| **Total** | **10 Turns** | **3 / 10 (30%)** | **10 / 10 (100%)** |

## 2. Live Ollama `qwen3:4b` Khmer Generation & Human Evaluation Boundary

- Structured JSON Schema decoding (`format: {narrative: string}`) preserves **5/5** live Khmer LLM sections with zero English CoT leakage, zero CJK characters, and zero fabricated currency numbers.
- Automated verification proves syntactic, numeric, and intent accuracy; independent native-speaker human fluency evaluation remains pending in `reports/v7_1/v7_1_khmer_human_evaluation_form.xlsx` (zero fabricated human ratings).
