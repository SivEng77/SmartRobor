package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.AiFinancialSimulation;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

public record AiFinancialSimulationResponse(
        UUID id,
        UUID userId,
        UUID projectId,
        UUID requestKey,
        String simulationType,
        String businessId,
        String whatIfType,
        BigDecimal investmentBudget,
        BigDecimal emergencyReserve,
        String currency,
        String premises,
        boolean simulatedEstimate,
        BigDecimal startupCostBase,
        BigDecimal monthlyFixedCostBase,
        BigDecimal breakEvenRevenue,
        BigDecimal breakEvenUnits,
        BigDecimal fundingGapBase,
        String aiVersion,
        String aiEngine,
        String disclaimer,
        JsonNode result,
        Instant createdAt
) {
    public static AiFinancialSimulationResponse from(AiFinancialSimulation entity) {
        return new AiFinancialSimulationResponse(
                entity.getId(),
                entity.getUserId(),
                entity.getProjectId(),
                entity.getRequestKey(),
                entity.getSimulationType(),
                entity.getBusinessId(),
                entity.getWhatIfType(),
                entity.getInvestmentBudget(),
                entity.getEmergencyReserve(),
                entity.getCurrency(),
                entity.getPremises(),
                Boolean.TRUE.equals(entity.getSimulatedEstimate()),
                entity.getStartupCostBase(),
                entity.getMonthlyFixedCostBase(),
                entity.getBreakEvenRevenue(),
                entity.getBreakEvenUnits(),
                entity.getFundingGapBase(),
                entity.getAiVersion(),
                entity.getAiEngine(),
                entity.getDisclaimer(),
                entity.getResponsePayloadJson(),
                entity.getCreatedAt()
        );
    }
}
