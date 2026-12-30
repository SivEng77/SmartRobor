package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.AiRiskAssessment;
import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

public record AiRiskAssessmentResponse(
        UUID id,
        UUID userId,
        UUID projectId,
        String businessId,
        String province,
        String businessRiskLevel,
        String dataUncertaintyLevel,
        String aiVersion,
        String aiEngine,
        boolean profitabilityPredictionEnabled,
        JsonNode result,
        Instant createdAt
) {
    public static AiRiskAssessmentResponse from(AiRiskAssessment entity) {
        return new AiRiskAssessmentResponse(
                entity.getId(),
                entity.getUserId(),
                entity.getProjectId(),
                entity.getBusinessId(),
                entity.getProvince(),
                entity.getBusinessRiskLevel(),
                entity.getDataUncertaintyLevel(),
                entity.getAiVersion(),
                entity.getAiEngine(),
                Boolean.TRUE.equals(entity.getProfitabilityPredictionEnabled()),
                entity.getResponsePayloadJson(),
                entity.getCreatedAt()
        );
    }
}
