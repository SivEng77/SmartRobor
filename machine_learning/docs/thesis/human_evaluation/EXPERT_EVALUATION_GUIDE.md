# Blinded Expert Recommendation Evaluation Guide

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


## Single-Blind Design & Scale (0–3)
Experts evaluate a randomized pool of 8 businesses (AI Top-5 + at least 3 non-recommended catalog controls) with AI ranks and scores hidden.
| Score | English | Khmer |
|---|---|---|
| `0` | Irrelevant | មិនសមស្រប |
| `1` | Slightly Relevant | សមស្របតិចតួច |
| `2` | Relevant | សមស្រប |
| `3` | Highly Relevant | សមស្របខ្លាំង |

Metrics computed server-side: `Precision@5`, `NDCG@5`, `Hit@5`, `Pool Recall@5`, quadratic weighted Cohen's kappa, and interval Krippendorff's alpha.
