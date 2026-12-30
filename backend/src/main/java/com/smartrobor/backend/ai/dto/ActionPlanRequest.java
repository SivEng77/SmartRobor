package com.smartrobor.backend.ai.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record ActionPlanRequest(
        @NotBlank(message = "businessId is required")
        @Size(max = 60)
        String businessId,
        @Valid
        UserBusinessProfileRequest profile,
        String language
) {
}
