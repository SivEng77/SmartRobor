"""Explainable 15-factor personalized recommendation engine (rule-based, NOT a profit probability)."""
from src.v6_6.scoring import RecommendationRequestV66, recommend_v66
from src.v7_1.recommendations import recommend_v71_with_alternatives
from src.v7_3.recommendations import WEIGHTS_15, recommend_v73

__all__ = [
    "RecommendationRequestV66",
    "WEIGHTS_15",
    "recommend_v73",
    "recommend_v71_with_alternatives",
    "recommend_v66",
]
