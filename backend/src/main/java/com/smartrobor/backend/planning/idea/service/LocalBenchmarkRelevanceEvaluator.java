package com.smartrobor.backend.planning.idea.service;

import com.smartrobor.backend.planning.idea.dto.LocalBenchmarkCitation;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository.ProvincialBenchmarkRow;
import java.text.Normalizer;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

/**
 * Evaluates whether provincial PostgreSQL market_benchmarks rows are genuinely relevant and current
 * for a specific AI business recommendation without inventing category mappings or mislabeling
 * unrelated sibling categories, broad sector parents, regulatory fees, or historical/future-dated
 * records as verified current market prices (R1 & M2).
 */
final class LocalBenchmarkRelevanceEvaluator {

    static final String TYPE_MARKET_PRICE = "MARKET_PRICE";
    static final String TYPE_REGULATORY_FEE = "REGULATORY_FEE";

    static final String STATUS_AVAILABLE = "AVAILABLE";
    static final String STATUS_PARTIALLY_AVAILABLE = "PARTIALLY_AVAILABLE";
    static final String STATUS_DATA_UNAVAILABLE = "DATA_UNAVAILABLE";

    static final String MESSAGE_DATA_UNAVAILABLE = "Data unavailable";
    static final String LABEL_SIMULATED_ONLY = "SIMULATED_ASSUMPTIONS_ONLY";
    static final String LABEL_VERIFIED_AND_SIMULATED = "VERIFIED_LOCAL_BENCHMARKS_AND_SIMULATED_MODEL_ESTIMATES";
    static final String LABEL_PARTIAL_VERIFIED_AND_SIMULATED =
            "PARTIAL_VERIFIED_LOCAL_BENCHMARKS_AND_SIMULATED_ASSUMPTIONS";

    private LocalBenchmarkRelevanceEvaluator() {
    }

    /**
     * Evaluates provincial benchmark rows against a single validated AI recommendation.
     *
     * Matching policy (R1):
     * - Verified price relevance requires an active product_categories path where the benchmark's
     *   category or an active ancestor matches a business-specific AI taxonomy descriptor
     *   (business_id, taxonomy_id, business_name, business_name_km, or subcategory).
     * - A shared broad sector parent (rec.category) NEVER establishes verified relevance for sibling
     *   child categories (e.g., Food and beverage -> Seafood must not verify prices for a coffee idea).
     * - A fresh MARKET_PRICE attached directly to the broad sector category itself is retained only as
     *   clearly labeled broadSectorContextBenchmarks and never counts toward verified localDbBenchmarks.
     * - maxAgeDays is a provisional configurable safeguard pending project-owner / thesis confirmation.
     */
    static IdeaBenchmarkEvaluation evaluateForRecommendation(
            String provinceDisplay,
            JsonNode recommendation,
            List<ProvincialBenchmarkRow> provincialRows,
            LocalDate evaluationDate,
            int maxAgeDays
    ) {
        String area = (provinceDisplay == null || provinceDisplay.isBlank()) ? "your area" : provinceDisplay.trim();
        // Extract the broad sector token independently first so repeating rec.category in
        // subcategory (or any other field) can never promote a broad ancestor into specific matching.
        Set<String> broadSectorTokens = extractBroadSectorTokens(recommendation);
        Set<String> specificTokens = extractSpecificTaxonomyTokens(recommendation, broadSectorTokens);
        int effectiveMaxAgeDays = Math.max(1, maxAgeDays);
        LocalDate freshnessCutoff = evaluationDate.minusDays(effectiveMaxAgeDays);

        List<LocalBenchmarkCitation> verifiedMarketPrices = new ArrayList<>();
        List<LocalBenchmarkCitation> regulatoryFeeReferences = new ArrayList<>();
        List<LocalBenchmarkCitation> historicalReferences = new ArrayList<>();
        List<LocalBenchmarkCitation> unverifiedFutureDateReferences = new ArrayList<>();
        List<LocalBenchmarkCitation> broadSectorContextBenchmarks = new ArrayList<>();

        for (ProvincialBenchmarkRow row : provincialRows) {
            if (row == null || row.citation() == null) {
                continue;
            }
            // Require a non-null category_id whose entire product_categories ancestor chain is active.
            if (row.citation().categoryId() == null || !row.categoryPathActive()) {
                continue;
            }

            LocalBenchmarkCitation citation = row.citation();
            LocalDate verifiedAt = citation.lastVerifiedAt();
            boolean isFutureOrMissingDate = verifiedAt == null || verifiedAt.isAfter(evaluationDate);
            boolean isHistorical = !isFutureOrMissingDate && verifiedAt.isBefore(freshnessCutoff);
            boolean isFresh = !isFutureOrMissingDate && !isHistorical;
            String type = citation.benchmarkType();

            // 1. Specific match: direct business/taxonomy match or active child under a specifically matched parent.
            if (matchesSpecificTaxonomy(row, specificTokens)) {
                if (isFutureOrMissingDate) {
                    unverifiedFutureDateReferences.add(citation);
                } else if (isHistorical) {
                    historicalReferences.add(citation);
                } else if (TYPE_MARKET_PRICE.equalsIgnoreCase(type)) {
                    verifiedMarketPrices.add(citation);
                } else if (TYPE_REGULATORY_FEE.equalsIgnoreCase(type)) {
                    // Regulatory fees never substitute for verified equipment, inventory, or rental market prices.
                    regulatoryFeeReferences.add(citation);
                }
                continue;
            }

            // 2. Direct broad-sector match (benchmark attached directly to the broad sector category itself,
            //    NOT an unrelated sibling child under that parent): keep only as non-verified contextual data.
            if (isFresh
                    && TYPE_MARKET_PRICE.equalsIgnoreCase(type)
                    && matchesDirectBroadSectorCategory(citation, broadSectorTokens)) {
                broadSectorContextBenchmarks.add(citation);
            }
        }

        if (!verifiedMarketPrices.isEmpty()) {
            List<String> guidance = new ArrayList<>();
            guidance.add(
                    "Cross-check the attached local market price benchmark source dates against current supplier quotes in "
                            + area + "."
            );
            if (!regulatoryFeeReferences.isEmpty()) {
                guidance.add(
                        "Confirm attached regulatory fee references directly with official authorities (CamDX/OBR, GDT, MISTI)."
                );
            }
            return new IdeaBenchmarkEvaluation(
                    STATUS_AVAILABLE,
                    "Verified local market benchmarks available for " + area,
                    LABEL_VERIFIED_AND_SIMULATED,
                    List.copyOf(guidance),
                    List.copyOf(verifiedMarketPrices),
                    List.copyOf(regulatoryFeeReferences),
                    List.copyOf(historicalReferences),
                    List.copyOf(unverifiedFutureDateReferences),
                    List.copyOf(broadSectorContextBenchmarks)
            );
        }

        List<String> missingGuidance = new ArrayList<>();
        missingGuidance.add(
                "Data unavailable: no current verified local market price benchmarks exist in PostgreSQL for this specific business category in "
                        + area + "."
        );
        missingGuidance.add(
                "All displayed cost figures are labeled model assumptions, not verified local quotes."
        );
        if (!broadSectorContextBenchmarks.isEmpty()) {
            missingGuidance.add(
                    "Broad sector records exist in PostgreSQL, but without a business-specific category match they are not verified market prices for this business."
            );
        }
        if (!historicalReferences.isEmpty()) {
            LocalDate latestHistorical = historicalReferences.stream()
                    .map(LocalBenchmarkCitation::lastVerifiedAt)
                    .filter(d -> d != null)
                    .max(LocalDate::compareTo)
                    .orElse(null);
            String dateSuffix = latestHistorical != null ? " (most recent: " + latestHistorical + ")" : "";
            missingGuidance.add(
                    "Only historical benchmark records exist for this category" + dateSuffix
                            + "; re-verify current prices locally before budgeting."
            );
        }
        if (!unverifiedFutureDateReferences.isEmpty()) {
            missingGuidance.add(
                    "Benchmark records with future or unverified verification dates were excluded from verified prices."
            );
        }
        if (!regulatoryFeeReferences.isEmpty()) {
            missingGuidance.add(
                    "Matching regulatory fee records were found separately, but they do not provide verified equipment, supplier, or rent prices."
            );
        }
        missingGuidance.add(
                "Collect at least 3 direct quotes from local suppliers and landlords in " + area
                        + " and verify official permit fees (CamDX/OBR, GDT, MISTI) before committing capital."
        );

        return new IdeaBenchmarkEvaluation(
                STATUS_DATA_UNAVAILABLE,
                MESSAGE_DATA_UNAVAILABLE,
                LABEL_SIMULATED_ONLY,
                List.copyOf(missingGuidance),
                List.of(),
                List.copyOf(regulatoryFeeReferences),
                List.copyOf(historicalReferences),
                List.copyOf(unverifiedFutureDateReferences),
                List.copyOf(broadSectorContextBenchmarks)
        );
    }

    /**
     * Produces a top-level disclosure strictly consistent with per-idea benchmark evaluations.
     */
    static TopLevelDisclosure aggregateTopLevel(
            String provinceDisplay,
            List<IdeaBenchmarkEvaluation> ideaEvaluations
    ) {
        String area = (provinceDisplay == null || provinceDisplay.isBlank()) ? "your area" : provinceDisplay.trim();
        if (ideaEvaluations == null || ideaEvaluations.isEmpty()) {
            return new TopLevelDisclosure(
                    STATUS_DATA_UNAVAILABLE,
                    MESSAGE_DATA_UNAVAILABLE,
                    LABEL_SIMULATED_ONLY,
                    List.of(
                            "Data unavailable: no verified local market price benchmarks were matched for recommendations in " + area + ".",
                            "All displayed cost figures are labeled model assumptions, not verified local quotes.",
                            "Collect at least 3 direct quotes from local suppliers and landlords in " + area
                                    + " and verify official permit fees (CamDX/OBR, GDT, MISTI) before committing capital."
                    ),
                    0
            );
        }

        int availableIdeas = 0;
        Set<UUID> distinctVerifiedIds = new LinkedHashSet<>();
        for (IdeaBenchmarkEvaluation eval : ideaEvaluations) {
            if (STATUS_AVAILABLE.equals(eval.status())) {
                availableIdeas++;
                for (LocalBenchmarkCitation citation : eval.verifiedMarketPrices()) {
                    if (citation.id() != null) {
                        distinctVerifiedIds.add(citation.id());
                    }
                }
            }
        }

        if (availableIdeas == 0) {
            Set<String> mergedGuidance = new LinkedHashSet<>();
            for (IdeaBenchmarkEvaluation eval : ideaEvaluations) {
                mergedGuidance.addAll(eval.verificationGuidance());
            }
            return new TopLevelDisclosure(
                    STATUS_DATA_UNAVAILABLE,
                    MESSAGE_DATA_UNAVAILABLE,
                    LABEL_SIMULATED_ONLY,
                    List.copyOf(mergedGuidance),
                    0
            );
        }

        if (availableIdeas == ideaEvaluations.size()) {
            return new TopLevelDisclosure(
                    STATUS_AVAILABLE,
                    "Verified local market benchmarks available for " + area,
                    LABEL_VERIFIED_AND_SIMULATED,
                    List.of(
                            "Cross-check the attached local benchmark source dates against current supplier quotes in " + area + "."
                    ),
                    distinctVerifiedIds.size()
            );
        }

        return new TopLevelDisclosure(
                STATUS_PARTIALLY_AVAILABLE,
                "Partial local market price data available; some ideas show Data unavailable",
                LABEL_PARTIAL_VERIFIED_AND_SIMULATED,
                List.of(
                        "Cross-check attached local benchmark source dates for covered ideas against current supplier quotes in " + area + ".",
                        "For ideas marked Data unavailable, collect at least 3 direct quotes from local suppliers and landlords in "
                                + area + " before committing capital."
                ),
                distinctVerifiedIds.size()
        );
    }

    private static boolean matchesSpecificTaxonomy(
            ProvincialBenchmarkRow row,
            Set<String> specificTokens
    ) {
        if (specificTokens.isEmpty()
                || row.categoryLineageNames() == null
                || row.categoryLineageNames().isEmpty()) {
            return false;
        }
        for (String lineageName : row.categoryLineageNames()) {
            String normalized = normalizeTaxonomyToken(lineageName);
            if (!normalized.isEmpty() && specificTokens.contains(normalized)) {
                return true;
            }
        }
        return false;
    }

    private static boolean matchesDirectBroadSectorCategory(
            LocalBenchmarkCitation citation,
            Set<String> broadSectorTokens
    ) {
        if (broadSectorTokens.isEmpty()) {
            return false;
        }
        String ownEn = normalizeTaxonomyToken(citation.categoryNameEn());
        String ownKm = normalizeTaxonomyToken(citation.categoryNameKm());
        return (!ownEn.isEmpty() && broadSectorTokens.contains(ownEn))
                || (!ownKm.isEmpty() && broadSectorTokens.contains(ownKm));
    }

    private static Set<String> extractBroadSectorTokens(JsonNode rec) {
        Set<String> tokens = new LinkedHashSet<>();
        if (rec == null || !rec.isObject()) {
            return tokens;
        }
        // Broad sector category is evaluated strictly as non-verified context, never as specific proof.
        addToken(tokens, rec, "category");
        return tokens;
    }

    private static Set<String> extractSpecificTaxonomyTokens(JsonNode rec, Set<String> broadSectorTokens) {
        Set<String> tokens = new LinkedHashSet<>();
        if (rec == null || !rec.isObject()) {
            return tokens;
        }
        // Only business-specific taxonomy identifiers qualify for verified benchmark matching.
        addToken(tokens, rec, "business_id");
        addToken(tokens, rec, "taxonomy_id");
        addToken(tokens, rec, "business_name");
        addToken(tokens, rec, "business_name_km");
        addToken(tokens, rec, "subcategory");
        // Prevent a broad category from being promoted into specific matching when duplicated
        // in subcategory or any other candidate field (R1).
        tokens.removeAll(broadSectorTokens);
        return tokens;
    }

    private static void addToken(Set<String> tokens, JsonNode rec, String field) {
        if (rec.hasNonNull(field) && rec.get(field).isString()) {
            String normalized = normalizeTaxonomyToken(rec.get(field).asString());
            if (!normalized.isEmpty()) {
                tokens.add(normalized);
            }
        }
    }

    static String normalizeTaxonomyToken(String raw) {
        if (raw == null || raw.isBlank()) {
            return "";
        }
        return Normalizer.normalize(raw, Normalizer.Form.NFKC)
                .replace("\u200b", "")
                .toLowerCase(Locale.ROOT)
                .replace("&", " and ")
                .replaceAll("[_\\-/]+", " ")
                .trim()
                .replaceAll("\\s+", " ");
    }

    record IdeaBenchmarkEvaluation(
            String status,
            String message,
            String assumptionLabel,
            List<String> verificationGuidance,
            List<LocalBenchmarkCitation> verifiedMarketPrices,
            List<LocalBenchmarkCitation> regulatoryFeeReferences,
            List<LocalBenchmarkCitation> historicalReferences,
            List<LocalBenchmarkCitation> unverifiedFutureDateReferences,
            List<LocalBenchmarkCitation> broadSectorContextBenchmarks
    ) {
    }

    record TopLevelDisclosure(
            String status,
            String message,
            String assumptionLabel,
            List<String> verificationGuidance,
            int localBenchmarksCount
    ) {
    }
}
