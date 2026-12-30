package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;
import java.util.List;

public record CompareBusinessesRequest(
        @NotEmpty(message = "businessIds is required")
        @Size(min = 2, max = 5, message = "Provide between 2 and 5 businessIds to compare")
        List<String> businessIds,
        UserBusinessProfileRequest profile
) {
}
