package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.util.Map;
import java.util.UUID;

public record FinancialWhatIfRequest(
        UUID projectId,
        UUID requestKey,
        @NotBlank(message = "whatIfType is required")
        String whatIfType,
        @NotBlank(message = "businessId is required")
        @Size(max = 60)
        String businessId,
        @NotNull(message = "investmentBudget is required")
        @DecimalMin("0.00") @DecimalMax("100000000000.00")
        BigDecimal investmentBudget,
        @DecimalMin("0.00") @DecimalMax("100000000000.00")
        BigDecimal emergencyReserve,
        String premises,
        String currency,
        @Size(max = 80)
        String province,
        Object parameter,
        String language,
        Map<String, Object> overrides
) {
}
