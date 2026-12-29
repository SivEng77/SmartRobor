# Researcher Configuration & REAL-Mode Readiness Gate Guide (V7.7.2)

## Configuration Precedence
1. Base defaults in `config/v77.json` (contains draft values `Namchheav`, `ACLEDA University of Business`, `Business Information Technology and Financial Technology`; unconfirmed fields left blank).
2. Persistent researcher updates saved via `/evaluation/admin` → **7. Study Settings** (`PUT /api/v7_7/admin/config`, logged in `evaluation_audit_log`).
3. Process environment variable overrides (documented in `.env.example`, never storing real secrets in git).

## Mandatory Fields Enforced Before `ACTIVATE REAL`
Activating `REAL` evaluation mode (`POST /api/v7_7/admin/mode`) is blocked with HTTP `422` unless **all 13 mandatory metadata fields** (`study_title_km`, `study_title_en`, `researcher_name`, `university_name`, `faculty_name`, `department_name`, `academic_program`, `supervisor_name`, `contact_info`, `academic_year`, `research_purpose_en`, `research_purpose_km`, `data_retention_period`) are non-empty non-placeholders **AND** `ethics_review_status` is set to `APPROVED_BY_SUPERVISOR`, `APPROVED_BY_ETHICS_AND_SUPERVISOR`, or `APPROVED`. `TEST` mode remains always available for development.
