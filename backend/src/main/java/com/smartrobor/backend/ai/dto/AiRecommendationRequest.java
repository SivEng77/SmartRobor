package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

public record AiRecommendationRequest(
        UUID projectId,
        UUID requestKey,
        @Size(max = 100) String province,
        @DecimalMin("9.5") @DecimalMax("15.0") Double latitude,
        @DecimalMin("102.0") @DecimalMax("108.0") Double longitude,
        String preferredLanguage,
        @DecimalMin("0.00") @DecimalMax("100000000000.00") BigDecimal investmentBudget,
        @DecimalMin("0.00") @DecimalMax("100000000000.00") BigDecimal emergencyReserve,
        String currency,
        String premises,
        String workCommitment,
        @DecimalMin("0.0") @DecimalMax("112.0") Double availableHoursPerWeek,
        String riskTolerance,
        @Size(max = 40) List<String> skills,
        @Size(max = 15) List<String> goals,
        @Size(max = 4) List<String> businessModes,
        @Size(max = 20) List<String> preferredCategories,
        @Size(max = 30) List<String> excludedCategories,
        @Size(max = 30) List<String> existingEquipment,
        Integer topN,
        Boolean includeRagEvidence
) {
}
