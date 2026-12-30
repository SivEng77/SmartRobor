package com.smartrobor.backend.ai.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Size;

public record MarketAnalyzeRequest(
        @Size(max = 80) String province,
        @Size(max = 80) String district,
        @Size(max = 80) String commune,
        @DecimalMin("9.5") @DecimalMax("15.0") Double latitude,
        @DecimalMin("102.0") @DecimalMax("108.0") Double longitude,
        Integer radiusM,
        @Size(max = 60) String businessId,
        @Size(max = 80) String categoryQuery,
        @Size(max = 120) String mocQuery,
        @Size(max = 60) String mocRegistrationId,
        String mocMode
) {
}
