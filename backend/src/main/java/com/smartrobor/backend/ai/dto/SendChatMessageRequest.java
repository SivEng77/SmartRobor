package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.util.UUID;

public record SendChatMessageRequest(
        UUID requestKey,
        @NotBlank(message = "message is required")
        @Size(max = 2500, message = "message must not exceed 2500 characters")
        String message,
        String language,
        String responseMode,
        Boolean useLlm,
        Integer topN
) {
}
