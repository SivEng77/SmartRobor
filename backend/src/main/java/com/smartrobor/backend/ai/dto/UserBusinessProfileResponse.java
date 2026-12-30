package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.UserBusinessProfile;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

public record UserBusinessProfileResponse(
        UUID id,
        UUID userId,
        String province,
        Double latitude,
        Double longitude,
        String preferredLanguage,
        BigDecimal investmentBudget,
        BigDecimal emergencyReserve,
        String currency,
        String premises,
        String workCommitment,
        Double availableHoursPerWeek,
        String riskTolerance,
        JsonNode skills,
        JsonNode goals,
        JsonNode businessModes,
        JsonNode preferredCategories,
        JsonNode excludedCategories,
        JsonNode existingEquipment,
        Instant createdAt,
        Instant updatedAt
) {
    public static UserBusinessProfileResponse from(UserBusinessProfile entity) {
        return new UserBusinessProfileResponse(
                entity.getId(),
                entity.getUserId(),
                entity.getProvince(),
                entity.getLatitude(),
                entity.getLongitude(),
                entity.getPreferredLanguage(),
                entity.getInvestmentBudget(),
                entity.getEmergencyReserve(),
                entity.getCurrency(),
                entity.getPremises(),
                entity.getWorkCommitment(),
                entity.getAvailableHoursPerWeek(),
                entity.getRiskTolerance(),
                entity.getSkillsJson(),
                entity.getGoalsJson(),
                entity.getBusinessModesJson(),
                entity.getPreferredCategoriesJson(),
                entity.getExcludedCategoriesJson(),
                entity.getExistingEquipmentJson(),
                entity.getCreatedAt(),
                entity.getUpdatedAt()
        );
    }
}
