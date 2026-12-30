package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.AiChatMessage;
import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

public record AiChatMessageResponse(
        UUID id,
        UUID conversationId,
        UUID requestKey,
        String role,
        String content,
        String language,
        String intent,
        String generationMode,
        String aiVersion,
        String aiEngine,
        boolean profitabilityPredictionEnabled,
        JsonNode metadata,
        Instant createdAt
) {
    public static AiChatMessageResponse from(AiChatMessage entity) {
        return new AiChatMessageResponse(
                entity.getId(),
                entity.getConversationId(),
                entity.getRequestKey(),
                entity.getRole(),
                entity.getContent(),
                entity.getLanguage(),
                entity.getIntent(),
                entity.getGenerationMode(),
                entity.getAiVersion(),
                entity.getAiEngine(),
                Boolean.TRUE.equals(entity.getProfitabilityPredictionEnabled()),
                entity.getMetadataJson(),
                entity.getCreatedAt()
        );
    }
}
