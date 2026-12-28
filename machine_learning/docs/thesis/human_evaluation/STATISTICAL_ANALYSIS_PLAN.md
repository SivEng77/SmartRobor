# Statistical Analysis Plan (V7.7.2)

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


## Standardized Reporting States
All statistical modules report explicit states: `NOT_STARTED`, `INSUFFICIENT_DATA`, `NOT_APPLICABLE`, `NOT_EVALUATED`, or `AVAILABLE`.
- **Mode Isolation:** Primary thesis statistics run strictly on `study_mode = 'REAL'` and `status = 'SUBMITTED'`, excluding `TEST`, `PILOT`, `DECLINED`, and `WITHDRAWN`.
- **Questionnaire Versioning:** `questionnaire_versions_observed` is tracked explicitly so responses across different instrument versions are flagged before pooling.
- **5-State Missing-Response Policy & SPSS Codes:** Only explicit 1–5 numerical answers (`ANSWERED`) enter means, medians, sample SD (`ddof=1`), IQR, 95% CIs (bootstrap for $n \ge 5$, Student-$t$ for $2 \le n < 5$), and Cronbach's alpha. `NOT_APPLICABLE` (`-98` in SPSS), `UNANSWERED` / `SKIPPED_BY_PARTICIPANT` (`-99` in SPSS), and `NOT_PRESENTED` (`-97` in SPSS) are preserved separately and never coerced to `0` or merged together.
- **Construct Minimum-Items Rule:** A participant's construct composite mean requires at least $\max(2, \lceil k/2 \rceil)$ valid numeric responses out of $k$ items in that construct; otherwise it is excluded from that construct's aggregate.
- **Expert IR Unjudged Exclusion:** Explicit `0` (`Irrelevant`) is preserved distinctly from `NULL` (`Unjudged` / `UNANSWERED`). Unjudged candidates are excluded from `Precision@5` and `NDCG@5`, and expert `evaluation_coverage_pct` is reported separately.
- **Internal Consistency:** Separate per-construct Cronbach's alpha, corrected item-total correlation, alpha-if-deleted, and bootstrap 95% CI (reporting `INSUFFICIENT_DATA` if $n < 5$ or variance $= 0$).
- **Nonparametric & Expert IR:** Exploratory Spearman $\rho$, Kruskal-Wallis $H$ ($\varepsilon^2$), `Precision@5`, `NDCG@5`, `Hit@5`, `Pool Recall@5`, quadratic weighted Cohen's kappa, and interval Krippendorff's alpha.
