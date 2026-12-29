package com.smartrobor.backend.planning.idea.dto;

import java.util.List;
import tools.jackson.databind.JsonNode;

public record GenerateBusinessIdeasResponse(
        String recommendationStatus,
        String aiVersion,
        String aiEngine,
        boolean profitabilityPredictionEnabled,
        String disclaimer,
        String guidanceEn,
        String guidanceKm,
        String localMarketDataStatus,
        String localMarketDataMessage,
        String assumptionLabel,
        List<String> verificationGuidance,
        int localBenchmarksCount,
        List<BusinessIdeaResponse> ideas,
        JsonNode emptyResultGuidance
) {
}
