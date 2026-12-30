package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.Size;
import java.util.UUID;

public record CreateConversationRequest(
        UUID projectId,
        @Size(max = 200) String title,
        String language
) {
}
