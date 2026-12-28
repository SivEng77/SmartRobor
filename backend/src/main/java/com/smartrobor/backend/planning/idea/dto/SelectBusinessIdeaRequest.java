package com.smartrobor.backend.planning.idea.dto;

import jakarta.validation.constraints.NotNull;
import java.util.UUID;

public record SelectBusinessIdeaRequest(
        @NotNull(message = "Idea ID is required")
        UUID ideaId
) {
}
