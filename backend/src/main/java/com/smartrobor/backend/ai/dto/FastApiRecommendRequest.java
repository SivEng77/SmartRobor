package com.smartrobor.backend.ai.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * Matches machine_learning/api/v75.py RecommendRequestV75.
 */
public record FastApiRecommendRequest(
        FastApiUserProfileV75 profile,
        @JsonProperty("top_n") int topN,
        @JsonProperty("include_rag_evidence") boolean includeRagEvidence
) {
}
