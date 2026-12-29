package com.smartrobor.backend.planning.idea.dto;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.UUID;

/**
 * Read-only projection of a verified PostgreSQL public.market_benchmarks row (with its approved
 * public.product_categories provenance) attached to AI suggestions.
 */
public record LocalBenchmarkCitation(
        UUID id,
        UUID categoryId,
        String categoryNameEn,
        String categoryNameKm,
        String benchmarkType,
        String itemName,
        String province,
        BigDecimal minCostUsd,
        BigDecimal maxCostUsd,
        String unitLabel,
        String sourceOrg,
        LocalDate lastVerifiedAt
) {
}
