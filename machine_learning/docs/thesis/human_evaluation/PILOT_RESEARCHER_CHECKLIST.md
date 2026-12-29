# Pilot Study Researcher Checklist & Analysis Template (V7.7.2)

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


## Pre-Pilot Checklist (Complete Before Activating `PILOT` Mode)
- [ ] Thesis supervisor has reviewed `HUMAN_EVALUATION_PROTOCOL.md`, consent forms, and `QUESTIONNAIRE_REVIEW_MATRIX.xlsx`.
- [ ] Researcher configuration updated in `/evaluation/admin` -> **Study Settings** (confirm full legal name, faculty, department, supervisor, official academic email, academic year).
- [ ] Native Khmer reviewer has reviewed `SmartRobor_Questionnaire_Khmer.docx` and `SmartRobor_Informed_Consent_Khmer.docx`.
- [ ] Local Ollama (`qwen3:4b`) and FastAPI (`port 8172`) health verified; `SMARTROBOR_EVAL_ADMIN_TOKEN` configured in environment.
- [ ] Mode deliberately switched from `TEST` to `PILOT` (`ACTIVATE PILOT`).

## During Each Pilot Session (5–10 Consenting Adults)
- [ ] Confirm participant is 18+ and consents voluntarily without coercion.
- [ ] Observe Screen 01–14 without prompting answers; record confusion points in `PILOT_OBSERVATION_FORM.docx`.
- [ ] Note start time, end time, device type (physical mobile vs laptop), and any technical/Khmer errors.
- [ ] Test at least one participant pausing/resuming and one test withdrawal check (if consented for flow verification).

## Post-Pilot Completion & Analysis Template
| Metric | Pilot Observation (N = ___) | Action Needed Before REAL Study |
|---|---|---|
| Mean completion time (target 10–20 min) | | |
| Confusing questionnaire items (by ID) | | |
| Khmer terminology / numeral issues | | |
| Technical / HTTP / mobile layout issues | | |
| Unclear AI recommendations or financial wording | | |
| Supervisor sign-off for `REAL` mode (`ACTIVATE REAL`) | Pending | |
