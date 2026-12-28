# SmartRobor AI V7.7.2 — Controlled Human Evaluation Protocol

- **Project:** SmartRobor AI (`V7.7.2` · Questionnaire `V7.7.2-Q3`)
- **Study Code:** `STUDY-SMARTROBOR-V77`
- **Researcher (Draft):** Namchheav *(confirm full legal name prior to REAL study)*
- **University (Draft):** ACLEDA University of Business
- **Research Fields / Program (Draft):** Business Information Technology and Financial Technology
- **Faculty / Department:** [Pending confirmation] / [Pending confirmation]
- **Thesis Supervisor:** [Pending supervisor name]
- **Academic Contact Email:** [Pending official academic email]
- **Academic Year:** [Pending academic year]
- **Approval Status:** `PENDING_SUPERVISOR_REVIEW` (Ref: [Not yet issued])
- **Evaluation Mode & Real Data Status:** Default `TEST` · `REAL participants = 0` (`NOT_STARTED`)


## 1. Study Purpose
To evaluate the usability, recommendation relevance, financial explanation clarity, and Khmer language quality of the SmartRobor AI academic prototype for Cambodian entrepreneurs and students.

## 2. Ethical Boundaries & Pseudonymous Privacy
- **Academic Prototype Disclaimer:** SmartRobor AI is a research prototype using simulated Cambodian financial benchmarks. **Startup profitability ML prediction remains disabled**, and scores are never probabilities of profit.
- **Consenting Adults Only (18+):** Consent checkboxes are never preselected. Underage or declining users exit cleanly with zero evaluation responses stored.
- **Pseudonymous Participation:** Participants receive a pseudonymous ID (`P-*`), a private Resume Credential (`RSM-*`), and a private Withdrawal Code (`WDR-*`) displayed immediately after informed consent on Screen 04. No names, personal emails, phone numbers, national IDs, or exact addresses are collected.
- **Conversation Logging OFF by Default:** Raw chat text is **not** recorded in the evaluation database unless the participant explicitly opts into the separate optional conversation-recording consent checkbox.
- **Mode Isolation & REAL Gate:** `TEST`, `PILOT`, and `REAL` records are strictly isolated in `.workbook/v7_7/evaluation.sqlite`. Activating `REAL` mode is blocked programmatically until all mandatory researcher metadata fields and explicit supervisor/institutional approval status are complete.

## 3. 14-Screen Participant Workflow (10–20 Minutes)
1. **Screen 01 (Welcome):** Start New Evaluation, Continue Previous Evaluation (secure recovery), Research Information, Withdraw Participation, Khmer/English switcher.
2. **Screen 02 (Research Information):** University, researcher draft details, study purpose, confidentiality, rights.
3. **Screen 03 (Informed Consent):** Four unchecked mandatory boxes + optional conversation-logging toggle + Accept/Decline.
4. **Screen 04 (Private Participation Receipt):** Displays `P-*`, `RSM-*`, `WDR-*` immediately after consent with Show/Hide, Copy, `.txt` Receipt Download, and Clear from Screen.
5. **Screen 05 (Participant Profile):** Optional non-identifying category, age band, business/AI experience, language, optional province.
6. **Screen 06 (Evaluation Instructions):** 3–4 balanced scenarios preview + 1–5 / NA rating guide.
7. **Screen 07 (AI Testing Workspace):** Embedded SmartRobor AI chat, Complete / Unable to Complete / Report a Problem controls.
8. **Screen 08 (Business Recommendations):** Live recommendation cards + relevance/budget/realism/clarity ratings.
9. **Screen 09 (Financial Evaluation):** Budget/reserve/currency summary + clarity/realism/risk ratings.
10. **Screen 10 (Khmer Language Evaluation):** 5 focused dimensions (Naturalness, Clarity, Grammar, Vocabulary, Contextual Understanding).
11. **Screen 11 (Structured Questionnaire):** 8 constructs, 31 single-focused Likert (1–5 + NA) items (`V7.7.2-Q3`).
12. **Screen 12 (General Feedback):** 6 optional qualitative prompts (`FB1`–`FB6`).
13. **Screen 13 (Review Responses):** Section completion summary, missing-item check, Jump-to-Edit buttons, final submit.
14. **Screen 14 (Submission Confirmation):** Confirmation, receipt download, and Shared-Device Exit button.

## 4. Standardized 12-Scenario Bank
| Code | Category | Difficulty | Scenario Title (EN) |
|---|---|---|---|
| `SCENARIO_01` | low_capital_student | easy | University Student with $150 and a Laptop (Phnom Penh) |
| `SCENARIO_02` | budget_and_reserve | easy | Battambang Entrepreneur with $5,000 and $1,000 Reserve |
| `SCENARIO_03` | negative_preferences | medium | Explicit Category Exclusion (No Coffee Shop / No Bar) |
| `SCENARIO_04` | khmer_budget_range | medium | Khmer Budget Range & KHR/USD Handling (Siem Reap) |
| `SCENARIO_05` | multi_turn_correction | medium | Multi-Turn Conversation with Province & Reserve Update |
| `SCENARIO_06` | khr_currency | medium | Khmer Riel Budget Expression (10 Million KHR in Kampong Cham) |
| `SCENARIO_07` | insufficient_capital | medium | Insufficient Capital for Physical Café ($200 Budget) |
| `SCENARIO_08` | existing_premises_owner | medium | Existing Family Shopfront with $8,000 in Preah Sihanouk |
| `SCENARIO_09` | ambiguous_missing_info | easy | Vague Beginner Request Without Budget or Currency |
| `SCENARIO_10` | comparison_and_risk | hard | Compare Two Businesses & Ask About Financial Risks |
| `SCENARIO_11` | moc_and_market_evidence | hard | Registered Companies & Local Market Evidence Inquiry |
| `SCENARIO_12` | unsupported_claim_abstention | hard | Profitability Guarantee & Unavailable Data Abstention Test |
