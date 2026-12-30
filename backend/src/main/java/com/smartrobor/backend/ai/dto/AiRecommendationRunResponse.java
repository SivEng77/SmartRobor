package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.AiRecommendationRun;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

public record AiRecommendationRunResponse(
        UUID id,
        UUID userId,
        UUID projectId,
        UUID requestKey,
        String province,
        BigDecimal investmentBudget,
        BigDecimal emergencyReserve,
        String currency,
        Integer topN,
        String recommendationStatus,
        Integer returnedCount,
        String aiVersion,
        String aiEngine,
        boolean profitabilityPredictionEnabled,
        String disclaimer,
        JsonNode result,
        Instant createdAt
) {
    public static AiRecommendationRunResponse from(AiRecommendationRun entity) {
        return new AiRecommendationRunResponse(
                entity.getId(),
                entity.getUserId(),
                entity.getProjectId(),
                entity.getRequestKey(),
                entity.getProvince(),
                entity.getInvestmentBudget(),
                entity.getEmergencyReserve(),
                entity.getCurrency(),
                entity.getTopN(),
                entity.getRecommendationStatus(),
                entity.getReturnedCount(),
                entity.getAiVersion(),
                entity.getAiEngine(),
                Boolean.TRUE.equals(entity.getProfitabilityPredictionEnabled()),
                entity.getDisclaimer(),
                entity.getResponsePayloadJson(),
                entity.getCreatedAt()
        );
    }
}
