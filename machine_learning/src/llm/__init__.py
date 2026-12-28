"""Local Ollama (Qwen3 4B) health, concurrency-bounded structured generation, and fallback attribution."""
from src.v7_3.llm_service import (
    BASELINE_MODEL,
    HOST,
    generate_structured_answer,
    generate_with_local_llm,
    get_llm_health,
    strip_think_tags,
    warmup_local_llm,
)

__all__ = [
    "BASELINE_MODEL", "HOST", "get_llm_health", "warmup_local_llm",
    "generate_with_local_llm", "generate_structured_answer", "strip_think_tags",
]
