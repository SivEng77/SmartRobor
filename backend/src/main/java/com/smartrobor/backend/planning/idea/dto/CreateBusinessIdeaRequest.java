package com.smartrobor.backend.planning.idea.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import tools.jackson.databind.JsonNode;

public record CreateBusinessIdeaRequest(
        @NotBlank(message = "Idea title is required")
        @Size(max = 200, message = "Idea title must not exceed 200 characters")
        String title,

        @NotBlank(message = "Idea summary is required")
        @Size(max = 10000, message = "Idea summary must not exceed 10000 characters")
        String summary,

        JsonNode assumptions,

        JsonNode risks,

        JsonNode validationChecklist
) {
}
