# Controlled Pilot Study Guide (`PILOT` Mode: 5–10 Participants)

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


## Objectives
1. Identify confusing questionnaire wording or unnatural Khmer phrasing.
2. Measure realistic completion duration (target 10–20 minutes).
3. Test mobile usability across real participant smartphones (distinct from emulated browser viewports).
4. Verify session recovery, withdrawal flow, AI recommendations, and financial explanation clarity.
5. Keep all `PILOT` data strictly separate from `REAL` thesis statistics.

## Activation Procedure (After Supervisor Approval Only)
1. Set `SMARTROBOR_EVAL_ADMIN_TOKEN` in environment and open `/evaluation/admin`.
2. Verify Researcher Configuration under **Study Settings**.
3. Switch mode from `TEST` to `PILOT` using `ACTIVATE PILOT` and an audit reason.
4. Conduct 5–10 supervised sessions using `PILOT_OBSERVATION_FORM.docx` and `PILOT_RESEARCHER_CHECKLIST.md`.
5. Export `PILOT` summary, refine wording if required (bumping questionnaire version), and keep `PILOT` separate from `REAL`.
