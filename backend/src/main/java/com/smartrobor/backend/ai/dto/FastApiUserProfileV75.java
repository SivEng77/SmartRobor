package com.smartrobor.backend.ai.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

/**
 * Matches machine_learning/src/v7_5/profiling.py UserProfileV75 (Pydantic Strict, extra="forbid").
 * Null fields are omitted so FastAPI applies its own provenance defaults cleanly.
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record FastApiUserProfileV75(
        String province,
        Double latitude,
        Double longitude,
        @JsonProperty("preferred_language") String preferredLanguage,
        @JsonProperty("investment_budget") Double investmentBudget,
        @JsonProperty("emergency_reserve") Double emergencyReserve,
        String currency,
        String premises,
        @JsonProperty("work_commitment") String workCommitment,
        @JsonProperty("available_hours_per_week") Double availableHoursPerWeek,
        @JsonProperty("risk_tolerance") String riskTolerance,
        List<String> skills,
        List<String> goals,
        @JsonProperty("business_modes") List<String> businessModes,
        @JsonProperty("preferred_categories") List<String> preferredCategories,
        @JsonProperty("excluded_categories") List<String> excludedCategories,
        @JsonProperty("existing_equipment") List<String> existingEquipment
) {
}
