package com.smartrobor.backend.ai.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.util.UUID;

public record RiskAssessRequest(
        UUID projectId,
        @NotBlank(message = "businessId is required")
        @Size(max = 60)
        String businessId,
        @Valid
        UserBusinessProfileRequest profile
) {
}
