package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record NluAnalyzeRequest(
        @NotBlank(message = "message is required")
        @Size(max = 2500)
        String message,
        Boolean hasPriorRecs,
        Boolean useSemanticFallback
) {
}
