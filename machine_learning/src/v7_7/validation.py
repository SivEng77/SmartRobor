"""Strict Pydantic validation schemas for SmartRobor AI V7.7.2 Human Evaluation.

Neutral-rating & missing-value guarantees:
- Zero preselected or backend-invented positive ratings (all optional rating fields default to None).
- Empty strings "" are normalized cleanly to None / UNANSWERED (NEVER coerced to 0).
- Explicit expert relevance score 0 (Irrelevant) is preserved distinctly from None (Unjudged).
- Supports all 5 questionnaire response states: ANSWERED, NOT_APPLICABLE, UNANSWERED,
  SKIPPED_BY_PARTICIPANT, NOT_PRESENTED — while preserving 100% backward compatibility with
  existing simple dict payloads {item_code: 1..5 | "NA" | None}.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictEvalModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


StudyMode = Literal["TEST", "PILOT", "REAL"]

ResponseStatus = Literal[
    "ANSWERED",
    "NOT_APPLICABLE",
    "UNANSWERED",
    "SKIPPED_BY_PARTICIPANT",
    "NOT_PRESENTED",
]

ParticipantGroup = Literal[
    "university_student",
    "potential_entrepreneur",
    "existing_business_owner",
    "business_financial_expert",
    "it_ai_specialist",
    "khmer_language_reviewer",
    "other",
    "prefer_not_to_say",
]

AgeGroup = Literal["18-24", "25-34", "35-44", "45-54", "55+", "prefer_not_to_say"]

ProvinceGroup = Literal[
    "Phnom Penh",
    "Siem Reap",
    "Battambang",
    "Preah Sihanouk",
    "Kampong Cham",
    "Kandal",
    "Other Province",
    "prefer_not_to_say",
]

EducationLevel = Literal[
    "high_school",
    "bachelor_student",
    "bachelor_degree",
    "postgraduate",
    "vocational_other",
    "prefer_not_to_say",
]

BusinessExperience = Literal[
    "none",
    "under_1y",
    "1_3y",
    "3_5y",
    "over_5y",
    "prefer_not_to_say",
]

AiFamiliarity = Literal[
    "never",
    "beginner",
    "intermediate",
    "advanced",
    "prefer_not_to_say",
]

TaskOutcome = Literal[
    "completed",
    "completed_with_difficulty",
    "partial",
    "not_completed",
    "skipped",
]


def _coerce_optional_int_1_5(v: Any) -> int | None:
    if v is None or v == "" or v == "NA" or v == "UNANSWERED":
        return None
    if isinstance(v, bool):
        raise ValueError("Boolean is not a valid 1-5 rating.")
    iv = int(v)
    if iv < 1 or iv > 5:
        raise ValueError("Rating must be between 1 and 5.")
    return iv


def normalize_questionnaire_answer_entry(item_code: str, raw: Any) -> tuple[int | None, str, int, str]:
    """Normalize any legacy or structured questionnaire response into (numeric_value, response_status, is_na, raw_code).

    Strictly prevents empty strings or None from becoming 0 or NOT_APPLICABLE.
    """
    if isinstance(raw, dict):
        status_raw = str(raw.get("response_status") or "").strip().upper()
        val_raw = raw.get("response_value")
        if val_raw == "":
            val_raw = None
        if status_raw == "ANSWERED":
            if val_raw is None or isinstance(val_raw, bool):
                raise ValueError(f"ANSWERED status for {item_code} requires an integer 1..5.")
            iv = int(val_raw)
            if iv < 1 or iv > 5:
                raise ValueError(f"Invalid Likert value for {item_code}: must be 1..5.")
            return iv, "ANSWERED", 0, str(iv)
        if status_raw == "NOT_APPLICABLE":
            return None, "NOT_APPLICABLE", 1, "NA"
        if status_raw in ("UNANSWERED", "SKIPPED_BY_PARTICIPANT", "NOT_PRESENTED"):
            return None, status_raw, 0, status_raw
        raise ValueError(f"Invalid response_status '{status_raw}' for {item_code}.")

    if raw is None or raw == "":
        return None, "UNANSWERED", 0, "UNANSWERED"
    if isinstance(raw, str):
        up = raw.strip().upper()
        if up == "" or up == "UNANSWERED":
            return None, "UNANSWERED", 0, "UNANSWERED"
        if up == "NA" or up == "NOT_APPLICABLE":
            return None, "NOT_APPLICABLE", 1, "NA"
        if up in ("SKIPPED_BY_PARTICIPANT", "NOT_PRESENTED"):
            return None, up, 0, up
        if up.isdigit():
            iv = int(up)
            if 1 <= iv <= 5:
                return iv, "ANSWERED", 0, str(iv)
        raise ValueError(f"Invalid Likert value '{raw}' for {item_code}: must be 1..5, 'NA', or valid status.")
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1 or raw > 5:
        raise ValueError(f"Invalid Likert value for {item_code}: must be 1..5 or 'NA'.")
    return raw, "ANSWERED", 0, str(raw)


class SessionStartRequest(StrictEvalModel):
    preferred_language: Literal["km", "en"] = "km"
    role_hint: ParticipantGroup = "university_student"
    device_class: Literal["desktop", "tablet", "mobile", "unknown"] = "unknown"


class SessionResumeRequest(StrictEvalModel):
    session_id: str | None = Field(default=None, min_length=6, max_length=40)
    participant_id: str | None = Field(default=None, min_length=4, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)


class ConsentSubmissionRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    decision: Literal["ACCEPT", "DECLINE"]
    is_adult_18_plus: bool = False
    understands_research_purpose: bool = False
    understands_voluntary_withdrawal: bool = False
    understands_prototype_limitations: bool = False
    consent_conversation_logging: bool = False
    preferred_language: Literal["km", "en"] = "km"


class ParticipantProfileRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    participant_group: ParticipantGroup = "prefer_not_to_say"
    age_group: AgeGroup = "prefer_not_to_say"
    province_group: ProvinceGroup = "prefer_not_to_say"
    education_level: EducationLevel = "prefer_not_to_say"
    business_experience: BusinessExperience = "prefer_not_to_say"
    ai_familiarity: AiFamiliarity = "prefer_not_to_say"
    preferred_language: Literal["km", "en"] = "km"


class TaskAttemptRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    scenario_code: str = Field(min_length=3, max_length=32)
    action: Literal["start", "complete"] = "complete"
    outcome: TaskOutcome = "completed"
    completion_time_sec: float | None = Field(default=None, ge=0, le=7200)
    error_count: int = Field(default=0, ge=0, le=100)
    assistance_requested: bool = False
    system_understood_input: Literal["yes", "partially", "no", "na", "unanswered"] = "unanswered"
    comments: str = Field(default="", max_length=1500)


class DraftSaveRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    current_step: int = Field(ge=1, le=15)
    expected_draft_version: int | None = Field(default=None, ge=0)
    preferred_language: Literal["km", "en"] | None = None
    draft_payload: dict[str, Any] = Field(default_factory=dict)


class RecommendationJudgmentItem(StrictEvalModel):
    scenario_code: str = Field(min_length=3, max_length=32)
    business_id: str = Field(default="general", max_length=64)
    business_name: str = Field(default="", max_length=160)
    relevance_rating: int | None = Field(default=None, ge=1, le=5)
    budget_fit_rating: int | None = Field(default=None, ge=1, le=5)
    cambodia_realism_rating: int | None = Field(default=None, ge=1, le=5)
    explanation_clarity_rating: int | None = Field(default=None, ge=1, le=5)
    unrealistic_flag: bool = False
    notes: str = Field(default="", max_length=1000)

    @field_validator("relevance_rating", "budget_fit_rating", "cambodia_realism_rating", "explanation_clarity_rating", mode="before")
    @classmethod
    def _clean_optional(cls, v):
        return _coerce_optional_int_1_5(v)


class FinancialJudgmentItem(StrictEvalModel):
    scenario_code: str = Field(min_length=3, max_length=32)
    budget_reserve_clarity: int | None = Field(default=None, ge=1, le=5)
    startup_cost_realism: int | None = Field(default=None, ge=1, le=5)
    risk_warning_clarity: int | None = Field(default=None, ge=1, le=5)
    # Neutral defaults: NEVER auto-True!
    simulated_disclaimer_noticed: bool | None = None
    simulated_disclaimer_choice: Literal["yes", "no", "unsure"] | None = None
    notes: str = Field(default="", max_length=1000)

    @field_validator("budget_reserve_clarity", "startup_cost_realism", "risk_warning_clarity", mode="before")
    @classmethod
    def _clean_optional(cls, v):
        return _coerce_optional_int_1_5(v)

    @field_validator("simulated_disclaimer_choice", mode="before")
    @classmethod
    def _clean_choice(cls, v):
        if v is None or v == "":
            return None
        return str(v).strip().lower()


class ConversationJudgmentItem(StrictEvalModel):
    scenario_code: str = Field(min_length=3, max_length=32)
    khmer_naturalness: int | None = Field(default=None, ge=1, le=5)
    khmer_clarity: int | None = Field(default=None, ge=1, le=5)
    khmer_grammar: int | None = Field(default=None, ge=1, le=5)
    khmer_vocabulary: int | None = Field(default=None, ge=1, le=5)
    intent_understanding: int | None = Field(default=None, ge=1, le=5)
    memory_consistency: int | None = Field(default=None, ge=1, le=5)
    response_speed_satisfaction: int | None = Field(default=None, ge=1, le=5)
    notes: str = Field(default="", max_length=1000)

    @field_validator(
        "khmer_naturalness", "khmer_clarity", "khmer_grammar", "khmer_vocabulary",
        "intent_understanding", "memory_consistency", "response_speed_satisfaction",
        mode="before",
    )
    @classmethod
    def _clean_optional(cls, v):
        return _coerce_optional_int_1_5(v)


class FinalSubmissionRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    questionnaire_answers: dict[str, Any] = Field(default_factory=dict)
    recommendation_judgments: list[RecommendationJudgmentItem] = Field(default_factory=list)
    financial_judgments: list[FinancialJudgmentItem] = Field(default_factory=list)
    conversation_judgments: list[ConversationJudgmentItem] = Field(default_factory=list)
    open_feedback: dict[str, str] = Field(default_factory=dict)

    @field_validator("questionnaire_answers")
    @classmethod
    def validate_likert_values(cls, v: dict[str, Any]):
        for code, raw in v.items():
            normalize_questionnaire_answer_entry(code, raw)
        return v


class WithdrawRequest(StrictEvalModel):
    participant_id: str = Field(min_length=4, max_length=40)
    withdrawal_code: str = Field(min_length=8, max_length=40)
    reason: str = Field(default="", max_length=500)


class ExpertRatingItem(StrictEvalModel):
    business_id: str = Field(min_length=1, max_length=80)
    # None = UNANSWERED (unjudged); 0 = explicit Irrelevant! Never coerce "" -> 0!
    relevance_score: int | None = Field(default=None, ge=0, le=3)
    capital_feasibility_ok: bool | None = None
    cambodia_realism_score: int | None = Field(default=None, ge=1, le=5)
    comment: str = Field(default="", max_length=800)

    @field_validator("relevance_score", mode="before")
    @classmethod
    def _clean_rel(cls, v):
        if v is None or v == "" or v == "UNANSWERED":
            return None
        if isinstance(v, bool):
            raise ValueError("Boolean is not a valid 0-3 relevance score.")
        iv = int(v)
        if iv < 0 or iv > 3:
            raise ValueError("Expert relevance_score must be 0, 1, 2, or 3.")
        return iv

    @field_validator("cambodia_realism_score", mode="before")
    @classmethod
    def _clean_realism(cls, v):
        return _coerce_optional_int_1_5(v)


class ExpertBlindSubmissionRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    scenario_code: str = Field(min_length=3, max_length=32)
    pool_seed: int = Field(ge=1)
    ratings: list[ExpertRatingItem] = Field(min_length=1, max_length=25)
    overall_comment: str = Field(default="", max_length=1500)


class KhmerReviewSubmissionRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    scenario_code: str = Field(min_length=3, max_length=32)
    sample_reference: str = Field(default="session_chat", max_length=120)
    criteria_scores: dict[str, int | Literal["NA", "UNANSWERED", ""] | None] = Field(default_factory=dict)
    issue_flags: list[str] = Field(default_factory=list)
    notes: str = Field(default="", max_length=1500)

    @field_validator("criteria_scores")
    @classmethod
    def validate_criteria(cls, v: dict[str, Any]):
        cleaned: dict[str, int | str | None] = {}
        for k, val in v.items():
            if val is None or val == "" or val == "UNANSWERED":
                cleaned[k] = None
            elif val == "NA":
                cleaned[k] = "NA"
            elif isinstance(val, bool) or not isinstance(val, int) or val < 1 or val > 5:
                raise ValueError(f"Invalid Khmer review score for {k}: must be 1..5, 'NA', or null.")
            else:
                cleaned[k] = val
        return cleaned


class EvalChatProxyRequest(StrictEvalModel):
    session_id: str = Field(min_length=6, max_length=40)
    resume_token: str = Field(min_length=12, max_length=64)
    scenario_code: str | None = Field(default=None, max_length=32)
    message: str = Field(min_length=1, max_length=2500)
    language: Literal["km", "en"] | None = None
    use_llm: bool = False
    top_n: Literal[1, 2, 3, 5, 10] = 5


class AdminModeSwitchRequest(StrictEvalModel):
    target_mode: StudyMode
    confirmation_phrase: str = Field(min_length=4, max_length=80)
    reason: str = Field(min_length=5, max_length=500)
    actor_label: str = Field(default="researcher", max_length=80)


class AdminTargetUpdateRequest(StrictEvalModel):
    targets: dict[str, int]
    reason: str = Field(default="Updated configurable recruitment targets", max_length=300)


class AdminResearcherConfigUpdateRequest(StrictEvalModel):
    study_title_en: str | None = Field(default=None, max_length=240)
    study_title_km: str | None = Field(default=None, max_length=240)
    researcher_name: str | None = Field(default=None, max_length=180)
    research_team_members: str | None = Field(default=None, max_length=300)
    university_name: str | None = Field(default=None, max_length=180)
    faculty_name: str | None = Field(default=None, max_length=180)
    department_name: str | None = Field(default=None, max_length=180)
    academic_program: str | None = Field(default=None, max_length=220)
    supervisor_name: str | None = Field(default=None, max_length=180)
    contact_info: str | None = Field(default=None, max_length=180)
    academic_year: str | None = Field(default=None, max_length=40)
    research_purpose_en: str | None = Field(default=None, max_length=1000)
    research_purpose_km: str | None = Field(default=None, max_length=1000)
    expected_duration_en: str | None = Field(default=None, max_length=80)
    expected_duration_km: str | None = Field(default=None, max_length=80)
    data_retention_period: str | None = Field(default=None, max_length=300)
    ethics_review_status: Literal[
        "PENDING_SUPERVISOR_REVIEW",
        "IN_REVIEW",
        "APPROVED_BY_SUPERVISOR",
        "APPROVED_BY_ETHICS_AND_SUPERVISOR",
        "APPROVED",
    ] | None = None
    approval_reference: str | None = Field(default=None, max_length=120)
    session_ttl_hours: int | None = Field(default=None, ge=1, le=720)
    reason: str = Field(default="Updated study researcher configuration", max_length=400)


class FeedbackCodeTagRequest(StrictEvalModel):
    researcher_code_tag: str = Field(min_length=1, max_length=80)
