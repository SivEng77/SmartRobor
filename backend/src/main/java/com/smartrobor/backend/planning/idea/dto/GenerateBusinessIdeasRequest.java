package com.smartrobor.backend.planning.idea.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.util.List;

/**
 * Optional overrides when triggering FastAPI V7.5 idea generation from a saved BusinessProject.
 * All fields may be omitted so the backend generates ideas directly from PostgreSQL project data.
 */
public record GenerateBusinessIdeasRequest(
        Integer topN,

        @DecimalMin(value = "0.00", message = "Emergency reserve must be non-negative")
        @DecimalMax(value = "100000000000.00", message = "Emergency reserve must not exceed 100000000000")
        BigDecimal emergencyReserve,

        String premises,

        String workCommitment,

        @DecimalMin(value = "0.0", message = "Available hours per week must be between 0 and 112")
        @DecimalMax(value = "112.0", message = "Available hours per week must be between 0 and 112")
        Double availableHoursPerWeek,

        String riskTolerance,

        @Size(max = 4, message = "Cannot specify more than 4 business modes")
        List<String> businessModes,

        @Size(max = 20, message = "Cannot specify more than 20 preferred categories")
        List<String> preferredCategories,

        @Size(max = 30, message = "Cannot specify more than 30 excluded categories")
        List<String> excludedCategories,

        @Size(max = 30, message = "Cannot specify more than 30 existing equipment items")
        List<String> existingEquipment,

        Boolean includeRagEvidence
) {
    public static GenerateBusinessIdeasRequest defaults() {
        return new GenerateBusinessIdeasRequest(null, null, null, null, null, null, null, null, null, null, null);
    }
}
