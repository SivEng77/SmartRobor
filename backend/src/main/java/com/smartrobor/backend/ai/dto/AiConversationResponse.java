package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.AiConversation;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

/**
 * Public conversation representation. Intentionally omits internal fastapiSessionToken.
 */
public record AiConversationResponse(
        UUID id,
        UUID userId,
        UUID projectId,
        String title,
        String language,
        String status,
        JsonNode memorySummary,
        Instant lastMessageAt,
        Instant createdAt,
        Instant updatedAt,
        List<AiChatMessageResponse> messages
) {
    public static AiConversationResponse from(AiConversation entity, List<AiChatMessageResponse> messages) {
        return new AiConversationResponse(
                entity.getId(),
                entity.getUserId(),
                entity.getProjectId(),
                entity.getTitle(),
                entity.getLanguage(),
                entity.getStatus(),
                entity.getMemorySummaryJson(),
                entity.getLastMessageAt(),
                entity.getCreatedAt(),
                entity.getUpdatedAt(),
                messages
        );
    }
}
