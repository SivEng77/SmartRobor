package com.smartrobor.backend.planning.idea.dto;

import com.smartrobor.backend.planning.idea.model.AiBusinessIdea;
import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

public record BusinessIdeaResponse(
        UUID id,
        UUID projectId,
        String title,
        String summary,
        JsonNode assumptions,
        JsonNode risks,
        JsonNode validationChecklist,
        boolean selected,
        Instant createdAt
) {
    public static BusinessIdeaResponse from(AiBusinessIdea idea, UUID selectedIdeaId) {
        return new BusinessIdeaResponse(
                idea.getId(),
                idea.getProjectId(),
                idea.getTitle(),
                idea.getSummary(),
                idea.getAssumptionsJson(),
                idea.getRisksJson(),
                idea.getValidationChecklistJson(),
                idea.getId() != null && idea.getId().equals(selectedIdeaId),
                idea.getCreatedAt()
        );
    }
}
