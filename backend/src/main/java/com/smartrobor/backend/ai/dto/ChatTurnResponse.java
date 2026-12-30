package com.smartrobor.backend.ai.dto;

import java.util.UUID;
import tools.jackson.databind.JsonNode;

public record ChatTurnResponse(
        UUID conversationId,
        AiChatMessageResponse userMessage,
        AiChatMessageResponse assistantMessage,
        JsonNode memorySummary,
        boolean idempotentReplay
) {
}
