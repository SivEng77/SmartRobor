"""Normalized 17-Table SQLite Database Layer for SmartRobor AI V7.7.1 Human Evaluation.

Preserves all 17 normalized tables from V7.7.0 and adds idempotent V7.7.1 additive migrations:
  - evaluation_sessions: expires_at, draft_version (optimistic lock), questionnaire_version
  - questionnaire_responses: questionnaire_version (preserves historical instrument semantics)
  - participant_feedback: researcher_code_tag (optional qualitative coding)
  - conversation_judgments: khmer_clarity, khmer_grammar, khmer_vocabulary
  - Persistent researcher_metadata updates stored in evaluation_studies.config_json
"""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from src.v7_7 import (
    QUESTIONNAIRE_VERSION,
    VERSION,
    get_db_path,
    load_v77_config,
    validate_researcher_config_for_real,
)
from src.v7_7.questionnaire import OPEN_FEEDBACK_QUESTIONS, QUESTIONNAIRE_SECTIONS
from src.v7_7.scenario_service import STANDARDIZED_SCENARIOS

SCHEMA_VERSION = "7.7.2-r3"
_DB_LOCK = threading.RLock()

REQUIRED_TABLES: tuple[str, ...] = (
    "evaluation_studies",
    "evaluation_participants",
    "evaluation_consents",
    "evaluation_sessions",
    "evaluation_scenarios",
    "evaluation_tasks",
    "evaluation_task_attempts",
    "questionnaire_sections",
    "questionnaire_questions",
    "questionnaire_responses",
    "recommendation_judgments",
    "conversation_judgments",
    "financial_judgments",
    "participant_feedback",
    "evaluation_events",
    "evaluation_exports",
    "evaluation_audit_log",
)

DDL_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS schema_migrations (
        migration_id TEXT PRIMARY KEY,
        applied_at TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_studies (
        study_id TEXT PRIMARY KEY,
        title_en TEXT NOT NULL,
        title_km TEXT NOT NULL,
        version TEXT NOT NULL,
        active_mode TEXT NOT NULL CHECK (active_mode IN ('TEST', 'PILOT', 'REAL')) DEFAULT 'TEST',
        recruitment_targets_json TEXT NOT NULL,
        config_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_participants (
        participant_id TEXT PRIMARY KEY,
        study_id TEXT NOT NULL REFERENCES evaluation_studies(study_id) ON DELETE RESTRICT,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        participant_group TEXT NOT NULL DEFAULT 'prefer_not_to_say',
        age_group TEXT NOT NULL DEFAULT 'prefer_not_to_say',
        province_group TEXT NOT NULL DEFAULT 'prefer_not_to_say',
        education_level TEXT NOT NULL DEFAULT 'prefer_not_to_say',
        business_experience TEXT NOT NULL DEFAULT 'prefer_not_to_say',
        ai_familiarity TEXT NOT NULL DEFAULT 'prefer_not_to_say',
        preferred_language TEXT NOT NULL CHECK (preferred_language IN ('km', 'en')) DEFAULT 'km',
        withdrawal_code_hash TEXT NOT NULL,
        withdrawal_code_salt TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'SUBMITTED', 'DECLINED', 'WITHDRAWN')) DEFAULT 'ACTIVE',
        withdrawn_at TEXT,
        withdrawal_reason TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_consents (
        consent_id INTEGER PRIMARY KEY AUTOINCREMENT,
        participant_id TEXT NOT NULL UNIQUE REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_id TEXT NOT NULL REFERENCES evaluation_studies(study_id) ON DELETE RESTRICT,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        decision TEXT NOT NULL CHECK (decision IN ('ACCEPT', 'DECLINE')),
        is_adult_18_plus INTEGER NOT NULL CHECK (is_adult_18_plus IN (0, 1)),
        understands_research_purpose INTEGER NOT NULL CHECK (understands_research_purpose IN (0, 1)),
        understands_voluntary_withdrawal INTEGER NOT NULL CHECK (understands_voluntary_withdrawal IN (0, 1)),
        understands_prototype_limitations INTEGER NOT NULL CHECK (understands_prototype_limitations IN (0, 1)),
        consent_conversation_logging INTEGER NOT NULL CHECK (consent_conversation_logging IN (0, 1)) DEFAULT 0,
        consent_language TEXT NOT NULL CHECK (consent_language IN ('km', 'en')) DEFAULT 'km',
        consent_version TEXT NOT NULL,
        recorded_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_sessions (
        session_id TEXT PRIMARY KEY,
        participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_id TEXT NOT NULL REFERENCES evaluation_studies(study_id) ON DELETE RESTRICT,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        resume_token_hash TEXT NOT NULL,
        resume_token_salt TEXT NOT NULL,
        device_class TEXT NOT NULL DEFAULT 'unknown',
        preferred_language TEXT NOT NULL CHECK (preferred_language IN ('km', 'en')) DEFAULT 'km',
        assigned_scenarios_json TEXT NOT NULL DEFAULT '[]',
        current_step INTEGER NOT NULL DEFAULT 1,
        draft_payload_json TEXT NOT NULL DEFAULT '{}',
        draft_version INTEGER NOT NULL DEFAULT 0,
        questionnaire_version TEXT NOT NULL DEFAULT 'V7.7.1-Q2',
        expires_at TEXT,
        status TEXT NOT NULL CHECK (status IN ('STARTED', 'CONSENTED', 'DECLINED', 'SUBMITTED', 'WITHDRAWN')) DEFAULT 'STARTED',
        started_at TEXT NOT NULL,
        submitted_at TEXT,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_scenarios (
        scenario_code TEXT PRIMARY KEY,
        study_id TEXT NOT NULL REFERENCES evaluation_studies(study_id) ON DELETE RESTRICT,
        order_index INTEGER NOT NULL,
        category TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        title_en TEXT NOT NULL,
        title_km TEXT NOT NULL,
        context_en TEXT NOT NULL,
        context_km TEXT NOT NULL,
        suggested_prompt_km TEXT NOT NULL,
        suggested_prompt_en TEXT NOT NULL,
        task_steps_json TEXT NOT NULL,
        profile_inputs_json TEXT NOT NULL,
        expected_reference_json TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_tasks (
        task_id INTEGER PRIMARY KEY AUTOINCREMENT,
        scenario_code TEXT NOT NULL REFERENCES evaluation_scenarios(scenario_code) ON DELETE CASCADE,
        step_index INTEGER NOT NULL,
        instruction_en TEXT NOT NULL,
        instruction_km TEXT NOT NULL,
        UNIQUE(scenario_code, step_index)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_task_attempts (
        attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL REFERENCES evaluation_sessions(session_id) ON DELETE CASCADE,
        participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        scenario_code TEXT NOT NULL REFERENCES evaluation_scenarios(scenario_code) ON DELETE RESTRICT,
        started_at TEXT NOT NULL,
        completed_at TEXT,
        completion_time_sec REAL,
        outcome TEXT NOT NULL CHECK (outcome IN ('in_progress', 'completed', 'completed_with_difficulty', 'partial', 'not_completed', 'skipped')) DEFAULT 'in_progress',
        error_count INTEGER NOT NULL DEFAULT 0,
        assistance_requested INTEGER NOT NULL DEFAULT 0,
        system_understood_input TEXT NOT NULL DEFAULT 'na',
        comments TEXT NOT NULL DEFAULT '',
        UNIQUE(session_id, scenario_code)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS questionnaire_sections (
        section_code TEXT PRIMARY KEY,
        construct_code TEXT NOT NULL UNIQUE,
        order_index INTEGER NOT NULL,
        title_en TEXT NOT NULL,
        title_km TEXT NOT NULL,
        description_en TEXT NOT NULL,
        description_km TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS questionnaire_questions (
        item_code TEXT PRIMARY KEY,
        section_code TEXT NOT NULL REFERENCES questionnaire_sections(section_code) ON DELETE CASCADE,
        construct_code TEXT NOT NULL,
        item_order INTEGER NOT NULL,
        question_type TEXT NOT NULL CHECK (question_type IN ('likert', 'open_text')) DEFAULT 'likert',
        text_en TEXT NOT NULL,
        text_km TEXT NOT NULL,
        scale_min INTEGER,
        scale_max INTEGER,
        allow_na INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS questionnaire_responses (
        response_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL REFERENCES evaluation_sessions(session_id) ON DELETE CASCADE,
        participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        questionnaire_version TEXT NOT NULL DEFAULT 'V7.7.1-Q2',
        item_code TEXT NOT NULL REFERENCES questionnaire_questions(item_code) ON DELETE RESTRICT,
        numeric_value INTEGER CHECK (numeric_value IS NULL OR (numeric_value >= 1 AND numeric_value <= 5)),
        is_na INTEGER NOT NULL CHECK (is_na IN (0, 1)) DEFAULT 0,
        response_status TEXT NOT NULL CHECK (response_status IN ('ANSWERED', 'NOT_APPLICABLE', 'UNANSWERED', 'SKIPPED_BY_PARTICIPANT', 'NOT_PRESENTED')) DEFAULT 'UNANSWERED',
        raw_code TEXT NOT NULL,
        recorded_at TEXT NOT NULL,
        UNIQUE(session_id, item_code)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS recommendation_judgments (
        judgment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL REFERENCES evaluation_sessions(session_id) ON DELETE CASCADE,
        participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        judgment_kind TEXT NOT NULL CHECK (judgment_kind IN ('participant', 'expert_blind')) DEFAULT 'participant',
        scenario_code TEXT NOT NULL,
        business_id TEXT NOT NULL,
        business_name TEXT NOT NULL DEFAULT '',
        pool_seed INTEGER,
        ai_rank INTEGER,
        is_in_ai_top5 INTEGER,
        relevance_score INTEGER,
        budget_fit_rating INTEGER,
        cambodia_realism_rating INTEGER,
        explanation_clarity_rating INTEGER,
        capital_feasibility_ok INTEGER,
        unrealistic_flag INTEGER NOT NULL DEFAULT 0,
        response_status TEXT NOT NULL DEFAULT 'ANSWERED',
        notes TEXT NOT NULL DEFAULT '',
        recorded_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS conversation_judgments (
        conv_judgment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL REFERENCES evaluation_sessions(session_id) ON DELETE CASCADE,
        participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        judgment_kind TEXT NOT NULL CHECK (judgment_kind IN ('participant', 'khmer_review')) DEFAULT 'participant',
        scenario_code TEXT NOT NULL,
        sample_reference TEXT NOT NULL DEFAULT '',
        khmer_naturalness INTEGER,
        khmer_clarity INTEGER,
        khmer_grammar INTEGER,
        khmer_vocabulary INTEGER,
        intent_understanding INTEGER,
        memory_consistency INTEGER,
        response_speed_satisfaction INTEGER,
        criteria_scores_json TEXT NOT NULL DEFAULT '{}',
        issue_flags_json TEXT NOT NULL DEFAULT '[]',
        notes TEXT NOT NULL DEFAULT '',
        recorded_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS financial_judgments (
        fin_judgment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL REFERENCES evaluation_sessions(session_id) ON DELETE CASCADE,
        participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        scenario_code TEXT NOT NULL,
        budget_reserve_clarity INTEGER,
        startup_cost_realism INTEGER,
        risk_warning_clarity INTEGER,
        simulated_disclaimer_noticed INTEGER,
        simulated_disclaimer_choice TEXT,
        notes TEXT NOT NULL DEFAULT '',
        recorded_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS participant_feedback (
        feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL REFERENCES evaluation_sessions(session_id) ON DELETE CASCADE,
        participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        question_code TEXT NOT NULL,
        response_text TEXT NOT NULL,
        pii_warning_flags_json TEXT NOT NULL DEFAULT '[]',
        researcher_code_tag TEXT NOT NULL DEFAULT '',
        recorded_at TEXT NOT NULL,
        UNIQUE(session_id, question_code)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT REFERENCES evaluation_sessions(session_id) ON DELETE SET NULL,
        participant_id TEXT REFERENCES evaluation_participants(participant_id) ON DELETE SET NULL,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        event_type TEXT NOT NULL,
        payload_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_exports (
        export_id TEXT PRIMARY KEY,
        study_id TEXT NOT NULL REFERENCES evaluation_studies(study_id) ON DELETE RESTRICT,
        study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
        export_format TEXT NOT NULL,
        row_count INTEGER NOT NULL DEFAULT 0,
        file_sha256 TEXT NOT NULL DEFAULT '',
        actor_label TEXT NOT NULL DEFAULT 'researcher',
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS evaluation_audit_log (
        audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
        study_id TEXT NOT NULL,
        action TEXT NOT NULL,
        actor_label TEXT NOT NULL,
        details_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_participants_mode_status ON evaluation_participants(study_mode, status)",
    "CREATE INDEX IF NOT EXISTS idx_sessions_mode_status ON evaluation_sessions(study_mode, status)",
    "CREATE INDEX IF NOT EXISTS idx_qresp_mode_item ON questionnaire_responses(study_mode, item_code)",
    "CREATE INDEX IF NOT EXISTS idx_task_att_mode ON evaluation_task_attempts(study_mode, scenario_code)",
    "CREATE INDEX IF NOT EXISTS idx_rec_judg_mode_kind ON recommendation_judgments(study_mode, judgment_kind)",
    "CREATE INDEX IF NOT EXISTS idx_conv_judg_mode_kind ON conversation_judgments(study_mode, judgment_kind)",
    "CREATE INDEX IF NOT EXISTS idx_events_mode_type ON evaluation_events(study_mode, event_type)",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_future(hours: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=int(hours))).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, col_def: str) -> None:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")


def _connect(db_path: Path | str | None = None) -> sqlite3.Connection:
    target = Path(db_path) if db_path else get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    with _DB_LOCK:
        conn = _connect(db_path)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_database(db_path: Path | str | None = None) -> dict[str, Any]:
    """Create/migrate all 17 normalized tables and idempotently seed study, scenarios, and questionnaire."""
    cfg = load_v77_config()
    now = utc_now()
    study_id = cfg["study_code"]
    meta = cfg["researcher_metadata"]

    with get_connection(db_path) as conn:
        for stmt in DDL_STATEMENTS:
            conn.execute(stmt)

        # Additive non-destructive V7.7.1 & V7.7.2 migrations for existing databases
        _ensure_column(conn, "evaluation_sessions", "draft_version", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "evaluation_sessions", "questionnaire_version", f"TEXT NOT NULL DEFAULT '{QUESTIONNAIRE_VERSION}'")
        _ensure_column(conn, "evaluation_sessions", "expires_at", "TEXT")
        _ensure_column(conn, "questionnaire_responses", "questionnaire_version", f"TEXT NOT NULL DEFAULT '{QUESTIONNAIRE_VERSION}'")
        _ensure_column(conn, "questionnaire_responses", "response_status", "TEXT NOT NULL DEFAULT 'UNANSWERED'")
        _ensure_column(conn, "recommendation_judgments", "response_status", "TEXT NOT NULL DEFAULT 'ANSWERED'")
        _ensure_column(conn, "financial_judgments", "simulated_disclaimer_choice", "TEXT")
        _ensure_column(conn, "participant_feedback", "researcher_code_tag", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "conversation_judgments", "khmer_clarity", "INTEGER")
        _ensure_column(conn, "conversation_judgments", "khmer_grammar", "INTEGER")
        _ensure_column(conn, "conversation_judgments", "khmer_vocabulary", "INTEGER")

        # Safe backfill for historical rows (NEVER reinterprets historical NA as UNANSWERED!)
        conn.execute(
            """
            UPDATE questionnaire_responses
            SET response_status = CASE
                WHEN numeric_value IS NOT NULL THEN 'ANSWERED'
                WHEN is_na = 1 THEN 'NOT_APPLICABLE'
                ELSE 'UNANSWERED'
            END
            WHERE response_status IS NULL
               OR (response_status = 'UNANSWERED' AND (numeric_value IS NOT NULL OR is_na = 1))
            """
        )

        # Non-destructive migration for pre-V7.7.2 financial_judgments where simulated_disclaimer_noticed was NOT NULL
        fj_cols_info = conn.execute("PRAGMA table_info(financial_judgments)").fetchall()
        noticed_notnull = any(r["name"] == "simulated_disclaimer_noticed" and r["notnull"] == 1 for r in fj_cols_info)
        if noticed_notnull:
            conn.execute(
                """
                CREATE TABLE financial_judgments_v772_tmp (
                    fin_judgment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL REFERENCES evaluation_sessions(session_id) ON DELETE CASCADE,
                    participant_id TEXT NOT NULL REFERENCES evaluation_participants(participant_id) ON DELETE CASCADE,
                    study_mode TEXT NOT NULL CHECK (study_mode IN ('TEST', 'PILOT', 'REAL')),
                    scenario_code TEXT NOT NULL,
                    budget_reserve_clarity INTEGER,
                    startup_cost_realism INTEGER,
                    risk_warning_clarity INTEGER,
                    simulated_disclaimer_noticed INTEGER,
                    simulated_disclaimer_choice TEXT,
                    notes TEXT NOT NULL DEFAULT '',
                    recorded_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                INSERT INTO financial_judgments_v772_tmp (
                    fin_judgment_id, session_id, participant_id, study_mode, scenario_code,
                    budget_reserve_clarity, startup_cost_realism, risk_warning_clarity,
                    simulated_disclaimer_noticed, simulated_disclaimer_choice, notes, recorded_at
                )
                SELECT
                    fin_judgment_id, session_id, participant_id, study_mode, scenario_code,
                    budget_reserve_clarity, startup_cost_realism, risk_warning_clarity,
                    simulated_disclaimer_noticed, simulated_disclaimer_choice, notes, recorded_at
                FROM financial_judgments
                """
            )
            conn.execute("DROP TABLE financial_judgments")
            conn.execute("ALTER TABLE financial_judgments_v772_tmp RENAME TO financial_judgments")

        conn.execute(
            "INSERT OR IGNORE INTO schema_migrations (migration_id, applied_at, notes) VALUES (?, ?, ?)",
            (SCHEMA_VERSION, now, "V7.7.2 additive migrations: 5 response_status states, neutral financial disclaimer choice"),
        )

        # Seed default study in TEST mode (never auto-activating PILOT or REAL mode)
        conn.execute(
            """
            INSERT OR IGNORE INTO evaluation_studies (
                study_id, title_en, title_km, version, active_mode,
                recruitment_targets_json, config_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                study_id,
                meta["study_title_en"],
                meta["study_title_km"],
                VERSION,
                "TEST",
                json.dumps(cfg["recruitment_plan"], ensure_ascii=False),
                json.dumps(cfg, ensure_ascii=False),
                now,
                now,
            ),
        )
        # Keep stored version field synced without touching active_mode or researcher overrides
        conn.execute(
            "UPDATE evaluation_studies SET version = ? WHERE study_id = ?",
            (VERSION, study_id),
        )

        # Seed 12 standardized scenarios (true UPSERT, never DELETE+INSERT)
        for sc in STANDARDIZED_SCENARIOS:
            conn.execute(
                """
                INSERT INTO evaluation_scenarios (
                    scenario_code, study_id, order_index, category, difficulty,
                    title_en, title_km, context_en, context_km,
                    suggested_prompt_km, suggested_prompt_en,
                    task_steps_json, profile_inputs_json, expected_reference_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(scenario_code) DO UPDATE SET
                    order_index = excluded.order_index,
                    category = excluded.category,
                    difficulty = excluded.difficulty,
                    title_en = excluded.title_en,
                    title_km = excluded.title_km,
                    context_en = excluded.context_en,
                    context_km = excluded.context_km,
                    suggested_prompt_km = excluded.suggested_prompt_km,
                    suggested_prompt_en = excluded.suggested_prompt_en,
                    task_steps_json = excluded.task_steps_json,
                    profile_inputs_json = excluded.profile_inputs_json,
                    expected_reference_json = excluded.expected_reference_json
                """,
                (
                    sc["scenario_code"],
                    study_id,
                    sc["order_index"],
                    sc["category"],
                    sc["difficulty"],
                    sc["title_en"],
                    sc["title_km"],
                    sc["context_en"],
                    sc["context_km"],
                    sc["suggested_prompt_km"],
                    sc["suggested_prompt_en"],
                    json.dumps({"en": sc["task_steps_en"], "km": sc["task_steps_km"]}, ensure_ascii=False),
                    json.dumps(sc["profile_inputs"], ensure_ascii=False),
                    json.dumps(sc["expected_reference"], ensure_ascii=False),
                ),
            )
            for step_i, (en_step, km_step) in enumerate(zip(sc["task_steps_en"], sc["task_steps_km"]), start=1):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO evaluation_tasks (
                        scenario_code, step_index, instruction_en, instruction_km
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (sc["scenario_code"], step_i, en_step, km_step),
                )

        # Seed 8 questionnaire sections + 31 Likert + 6 open feedback items (true UPSERT)
        item_order = 1
        for sec_idx, sec in enumerate(QUESTIONNAIRE_SECTIONS, start=1):
            conn.execute(
                """
                INSERT INTO questionnaire_sections (
                    section_code, construct_code, order_index,
                    title_en, title_km, description_en, description_km
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(section_code) DO UPDATE SET
                    order_index = excluded.order_index,
                    title_en = excluded.title_en,
                    title_km = excluded.title_km,
                    description_en = excluded.description_en,
                    description_km = excluded.description_km
                """,
                (
                    sec["section_code"],
                    sec["construct_code"],
                    sec_idx,
                    sec["title_en"],
                    sec["title_km"],
                    sec["description_en"],
                    sec["description_km"],
                ),
            )
            for q in sec["questions"]:
                conn.execute(
                    """
                    INSERT INTO questionnaire_questions (
                        item_code, section_code, construct_code, item_order,
                        question_type, text_en, text_km, scale_min, scale_max, allow_na
                    ) VALUES (?, ?, ?, ?, 'likert', ?, ?, 1, 5, 1)
                    ON CONFLICT(item_code) DO UPDATE SET
                        item_order = excluded.item_order,
                        text_en = excluded.text_en,
                        text_km = excluded.text_km
                    """,
                    (
                        q["item_code"],
                        sec["section_code"],
                        sec["construct_code"],
                        item_order,
                        q["text_en"],
                        q["text_km"],
                    ),
                )
                item_order += 1

        conn.execute(
            """
            INSERT INTO questionnaire_sections (
                section_code, construct_code, order_index,
                title_en, title_km, description_en, description_km
            ) VALUES ('OPEN', 'FEEDBACK', 9, 'Open-Ended Feedback', 'មតិយោបល់បើកទូលាយ',
                      'Optional qualitative feedback questions.', 'សំណួរមតិយោបល់បើកទូលាយ (មិនតម្រូវឱ្យបំពេញ)។')
            ON CONFLICT(section_code) DO UPDATE SET
                title_en = excluded.title_en,
                title_km = excluded.title_km,
                description_km = excluded.description_km
            """
        )
        for fb_idx, fb in enumerate(OPEN_FEEDBACK_QUESTIONS, start=1):
            conn.execute(
                """
                INSERT INTO questionnaire_questions (
                    item_code, section_code, construct_code, item_order,
                    question_type, text_en, text_km, scale_min, scale_max, allow_na
                ) VALUES (?, 'OPEN', 'FEEDBACK', ?, 'open_text', ?, ?, NULL, NULL, 1)
                ON CONFLICT(item_code) DO UPDATE SET
                    item_order = excluded.item_order,
                    text_en = excluded.text_en,
                    text_km = excluded.text_km
                """,
                (fb["code"], 100 + fb_idx, fb["prompt_en"], fb["prompt_km"]),
            )

        tables = [
            r["name"]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        ]

    return {
        "db_path": str(Path(db_path) if db_path else get_db_path()),
        "schema_version": SCHEMA_VERSION,
        "study_id": study_id,
        "required_tables_present": all(t in tables for t in REQUIRED_TABLES),
        "table_count": len([t for t in REQUIRED_TABLES if t in tables]),
    }


def log_audit(
    conn: sqlite3.Connection,
    *,
    study_id: str,
    action: str,
    actor_label: str,
    details: dict[str, Any] | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO evaluation_audit_log (study_id, action, actor_label, details_json, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (study_id, action, actor_label, json.dumps(details or {}, ensure_ascii=False), utc_now()),
    )


def get_active_study(db_path: Path | str | None = None) -> dict[str, Any]:
    init_database(db_path)
    file_cfg = load_v77_config()
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM evaluation_studies WHERE study_id = ?",
            (file_cfg["study_code"],),
        ).fetchone()
        if not row:
            raise RuntimeError("Default evaluation study record missing.")
        stored_cfg = json.loads(row["config_json"] or "{}")
        # Merge base file config -> stored DB overrides (admin UI updates) -> explicit env overrides
        merged_meta = dict(file_cfg["researcher_metadata"])
        for k, v in (stored_cfg.get("researcher_metadata") or {}).items():
            # Keep stored non-placeholder updates from researcher admin UI
            if v is not None and not str(v).startswith("[CONFIGURE"):
                merged_meta[k] = v
        # Re-apply explicit process env overrides on top if set
        import os
        env_map = {
            "SMARTROBOR_RESEARCHER_NAME": "researcher_name",
            "SMARTROBOR_RESEARCH_TEAM": "research_team_members",
            "SMARTROBOR_UNIVERSITY": "university_name",
            "SMARTROBOR_FACULTY": "faculty_name",
            "SMARTROBOR_DEPARTMENT": "department_name",
            "SMARTROBOR_PROGRAM": "academic_program",
            "SMARTROBOR_SUPERVISOR": "supervisor_name",
            "SMARTROBOR_CONTACT": "contact_info",
            "SMARTROBOR_CONTACT_EMAIL": "contact_info",
            "SMARTROBOR_ACADEMIC_YEAR": "academic_year",
            "SMARTROBOR_APPROVAL_STATUS": "ethics_review_status",
            "SMARTROBOR_APPROVAL_REF": "approval_reference",
        }
        for ek, fld in env_map.items():
            ev = os.environ.get(ek, "").strip()
            if ev:
                merged_meta[fld] = ev

        session_ttl = int(stored_cfg.get("session_ttl_hours") or file_cfg.get("session_ttl_hours") or 72)
        readiness = validate_researcher_config_for_real(merged_meta)
        return {
            "study_id": row["study_id"],
            "title_en": merged_meta.get("study_title_en") or row["title_en"],
            "title_km": merged_meta.get("study_title_km") or row["title_km"],
            "version": VERSION,
            "questionnaire_version": QUESTIONNAIRE_VERSION,
            "active_mode": row["active_mode"],
            "session_ttl_hours": session_ttl,
            "recruitment_plan": json.loads(row["recruitment_targets_json"]),
            "researcher_metadata": merged_meta,
            "researcher_config_validation": readiness,
            "estimated_duration_minutes": file_cfg["estimated_duration_minutes"],
            "store_raw_chat_by_default": file_cfg["store_raw_chat_by_default"],
            "profitability_prediction_enabled": file_cfg["profitability_prediction_enabled"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }


def update_researcher_configuration(
    updates: dict[str, Any],
    *,
    reason: str = "Updated study researcher configuration",
    actor_label: str = "researcher_admin",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Persist validated researcher configuration updates in SQLite with full audit logging."""
    study = get_active_study(db_path)
    meta = dict(study["researcher_metadata"])
    session_ttl = study["session_ttl_hours"]
    changed_fields: list[str] = []

    for k, v in updates.items():
        if v is None or k == "reason":
            continue
        if k == "session_ttl_hours":
            session_ttl = int(v)
            changed_fields.append(k)
        else:
            meta[k] = str(v).strip()
            changed_fields.append(k)

    now = utc_now()
    cfg_payload = load_v77_config()
    cfg_payload["researcher_metadata"] = meta
    cfg_payload["session_ttl_hours"] = session_ttl

    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE evaluation_studies
            SET title_en = ?, title_km = ?, config_json = ?, updated_at = ?
            WHERE study_id = ?
            """,
            (
                meta.get("study_title_en") or study["title_en"],
                meta.get("study_title_km") or study["title_km"],
                json.dumps(cfg_payload, ensure_ascii=False),
                now,
                study["study_id"],
            ),
        )
        log_audit(
            conn,
            study_id=study["study_id"],
            action="RESEARCHER_CONFIG_UPDATED",
            actor_label=actor_label,
            details={"changed_fields": changed_fields, "reason": reason},
        )
    return get_active_study(db_path)
