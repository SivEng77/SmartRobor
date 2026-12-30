package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record RagSearchRequest(
        @NotBlank(message = "query is required")
        @Size(max = 600)
        String query,
        String method,
        @Min(1) @Max(15) Integer k,
        @Size(max = 80) String province,
        @Size(max = 80) String sector,
        @Size(max = 60) String sourceType,
        String language
) {
}
