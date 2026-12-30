package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.AiBusinessPlan;
import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

/**
 * Public business plan representation. Intentionally omits server-side fastapiV7Token.
 */
public record AiBusinessPlanResponse(
        UUID id,
        UUID userId,
        UUID projectId,
        UUID requestKey,
        String title,
        String businessName,
        String businessCategory,
        String province,
        String language,
        Integer versionNo,
        boolean exportReady,
        JsonNode plan,
        JsonNode swot,
        JsonNode canvas,
        JsonNode financial,
        JsonNode market,
        JsonNode roadmap,
        String aiVersion,
        String aiEngine,
        boolean profitabilityPredictionEnabled,
        Instant createdAt,
        Instant updatedAt
) {
    public static AiBusinessPlanResponse from(AiBusinessPlan entity) {
        boolean canExport = entity.getFastapiV7ProjectId() != null
                && !entity.getFastapiV7ProjectId().isBlank()
                && entity.getFastapiV7Token() != null
                && !entity.getFastapiV7Token().isBlank();
        return new AiBusinessPlanResponse(
                entity.getId(),
                entity.getUserId(),
                entity.getProjectId(),
                entity.getRequestKey(),
                entity.getTitle(),
                entity.getBusinessName(),
                entity.getBusinessCategory(),
                entity.getProvince(),
                entity.getLanguage(),
                entity.getVersionNo(),
                canExport,
                entity.getPlanJson(),
                entity.getSwotJson(),
                entity.getCanvasJson(),
                entity.getFinancialJson(),
                entity.getMarketJson(),
                entity.getRoadmapJson(),
                entity.getAiVersion(),
                entity.getAiEngine(),
                Boolean.TRUE.equals(entity.getProfitabilityPredictionEnabled()),
                entity.getCreatedAt(),
                entity.getUpdatedAt()
        );
    }
}
