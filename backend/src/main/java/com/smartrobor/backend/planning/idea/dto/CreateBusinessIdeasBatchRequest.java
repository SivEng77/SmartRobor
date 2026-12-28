package com.smartrobor.backend.planning.idea.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.util.List;

public record CreateBusinessIdeasBatchRequest(
        @NotEmpty(message = "At least one business idea is required")
        @Size(max = 20, message = "Cannot save more than 20 business ideas in one request")
        // @NotNull on the element ensures null entries inside the JSON array report Bean Validation fieldErrors.
        List<@NotNull(message = "Idea entry cannot be null") @Valid CreateBusinessIdeaRequest> ideas
) {
}
