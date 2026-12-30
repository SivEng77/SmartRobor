package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.UUID;

public record CreateAiFeedbackRequest(
        @NotBlank(message = "targetType is required")
        String targetType,
        @NotNull(message = "targetId is required")
        UUID targetId,
        @Min(1) @Max(5) Integer rating,
        Boolean helpful,
        @Size(max = 2000) String comment,
        @Size(max = 40) String aiVersion
) {
}
