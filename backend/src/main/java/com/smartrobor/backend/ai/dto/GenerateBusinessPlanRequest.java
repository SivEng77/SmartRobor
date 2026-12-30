package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

public record GenerateBusinessPlanRequest(
        UUID projectId,
        UUID requestKey,
        @Size(max = 180) String projectName,
        @NotBlank(message = "businessName is required")
        @Size(max = 180) String businessName,
        @Size(max = 80) String businessCategory,
        @NotBlank(message = "province is required")
        @Size(max = 80) String province,
        @Size(max = 120) String district,
        @DecimalMin("9.5") @DecimalMax("15.0") Double latitude,
        @DecimalMin("102.0") @DecimalMax("108.0") Double longitude,
        @DecimalMin("0.00") @DecimalMax("100000000000.00") BigDecimal investmentBudget,
        @DecimalMin("0.00") @DecimalMax("100000000000.00") BigDecimal emergencyReserve,
        String currency,
        String language,
        String availablePremises,
        String businessType,
        @Size(max = 2500) String businessDescription,
        @Size(max = 25) List<String> skills,
        @Size(max = 25) List<String> existingEquipment,
        Boolean applySimulatedTemplate,
        Boolean useLlm
) {
}
