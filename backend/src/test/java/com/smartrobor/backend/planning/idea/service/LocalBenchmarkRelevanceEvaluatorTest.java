package com.smartrobor.backend.planning.idea.service;

import static org.assertj.core.api.Assertions.assertThat;

import com.smartrobor.backend.planning.idea.dto.LocalBenchmarkCitation;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository.ProvincialBenchmarkRow;
import com.smartrobor.backend.planning.idea.service.LocalBenchmarkRelevanceEvaluator.IdeaBenchmarkEvaluation;
import com.smartrobor.backend.planning.idea.service.LocalBenchmarkRelevanceEvaluator.TopLevelDisclosure;
import com.smartrobor.backend.support.FastApiV75TestFixtures;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.node.ObjectNode;

/**
 * Permanent regression tests for R1: prevents shared broad parent categories or unrelated sibling
 * categories from verifying local market prices while preserving legitimate direct/taxonomy matches.
 */
class LocalBenchmarkRelevanceEvaluatorTest {

    private static final LocalDate TODAY = LocalDate.of(2026, 12, 28);
    private static final int MAX_AGE_DAYS = 365;

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Test
    void excludesUnrelatedSiblingSeafoodBenchmarkUnderSharedFoodAndBeverageParent() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        // Codex reproduction: Food and beverage -> Seafood -> Frozen shrimp.
        ProvincialBenchmarkRow frozenShrimp = row(
                "MARKET_PRICE",
                "Seafood",
                "គ្រឿងសមុទ្រ",
                true,
                List.of("Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ", "Seafood", "គ្រឿងសមុទ្រ"),
                "Frozen shrimp",
                "Phnom Penh",
                "8.50",
                "12.00",
                "pilot",
                TODAY.minusDays(5)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(frozenShrimp), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.message()).isEqualTo("Data unavailable");
        assertThat(eval.assumptionLabel()).isEqualTo("SIMULATED_ASSUMPTIONS_ONLY");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.broadSectorContextBenchmarks()).isEmpty();
        assertThat(eval.verificationGuidance()).anyMatch(g -> g.contains("Data unavailable"));
    }

    @Test
    void separatesTwoUnrelatedSiblingCategoriesUnderSharedParent() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        ProvincialBenchmarkRow cafeEspresso = row(
                "MARKET_PRICE",
                "Cafe",
                "កាហ្វេ",
                true,
                List.of("Food and beverage", "Cafe", "កាហ្វេ"),
                "Espresso machine starter kit",
                "Phnom Penh",
                "650.00",
                "1200.00",
                "pilot",
                TODAY.minusDays(10)
        );
        ProvincialBenchmarkRow seafoodSibling = row(
                "MARKET_PRICE",
                "Seafood",
                "គ្រឿងសមុទ្រ",
                true,
                List.of("Food and beverage", "Seafood", "គ្រឿងសមុទ្រ"),
                "Frozen shrimp",
                "Phnom Penh",
                "8.50",
                "12.00",
                "pilot",
                TODAY.minusDays(10)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(cafeEspresso, seafoodSibling), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("AVAILABLE");
        assertThat(eval.verifiedMarketPrices()).hasSize(1);
        assertThat(eval.verifiedMarketPrices().get(0).itemName()).isEqualTo("Espresso machine starter kit");
        assertThat(eval.verifiedMarketPrices())
                .extracting(LocalBenchmarkCitation::itemName)
                .doesNotContain("Frozen shrimp");
    }

    @Test
    void acceptsValidDirectBusinessCategoryAndSpecificTaxonomyChildMatches() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);

        // Direct category match on business_name / business_name_km.
        ProvincialBenchmarkRow directBusinessMatch = row(
                "MARKET_PRICE",
                "Mobile Coffee Cart",
                "រទេះលក់កាហ្វេចល័ត",
                true,
                List.of("Food and beverage", "Mobile Coffee Cart", "រទេះលក់កាហ្វេចល័ត"),
                "Custom steel coffee cart",
                "Phnom Penh",
                "450.00",
                "850.00",
                "pilot",
                TODAY.minusDays(7)
        );

        // Approved specific taxonomy child match: Food and beverage -> Cafe (taxonomy_id=cafe) -> Coffee Equipment.
        ProvincialBenchmarkRow specificTaxonomyChild = row(
                "MARKET_PRICE",
                "Coffee Equipment",
                "ឧបករណ៍កាហ្វេ",
                true,
                List.of("Food and beverage", "Cafe", "Coffee Equipment"),
                "Commercial grinder",
                "Phnom Penh",
                "220.00",
                "380.00",
                "pilot",
                TODAY.minusDays(7)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(directBusinessMatch, specificTaxonomyChild), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("AVAILABLE");
        assertThat(eval.assumptionLabel()).isEqualTo("VERIFIED_LOCAL_BENCHMARKS_AND_SIMULATED_MODEL_ESTIMATES");
        assertThat(eval.verifiedMarketPrices()).hasSize(2);
        assertThat(eval.verifiedMarketPrices())
                .extracting(LocalBenchmarkCitation::itemName)
                .containsExactly("Custom steel coffee cart", "Commercial grinder");
    }

    @Test
    void treatsSharedBroadParentWithoutSpecificMatchAsContextOnlyNotVerifiedPrice() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);

        // Benchmark attached directly to broad sector root "Food and beverage" with no specific taxonomy match.
        ProvincialBenchmarkRow broadParentOnly = row(
                "MARKET_PRICE",
                "Food and beverage",
                "ម្ហូបអាហារ និងភេសជ្ជៈ",
                true,
                List.of("Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ"),
                "General kitchen table",
                "Phnom Penh",
                "80.00",
                "150.00",
                "pilot",
                TODAY.minusDays(3)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(broadParentOnly), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.message()).isEqualTo("Data unavailable");
        assertThat(eval.assumptionLabel()).isEqualTo("SIMULATED_ASSUMPTIONS_ONLY");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.broadSectorContextBenchmarks()).hasSize(1);
        assertThat(eval.broadSectorContextBenchmarks().get(0).itemName()).isEqualTo("General kitchen table");
    }

    @Test
    void rejectsInactiveChildInactiveParentUncategorizedRegulatoryHistoricalAndFutureDateBenchmarks() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);

        // Inactive child or inactive parent -> pathActive=false from recursive CTE.
        ProvincialBenchmarkRow inactivePath = row(
                "MARKET_PRICE", "Cafe", "កាហ្វេ", false,
                List.of("Food and beverage", "Cafe"), "Inactive espresso", "Phnom Penh",
                "500.00", "900.00", "pilot", TODAY.minusDays(2)
        );
        // Uncategorized (category_id = null).
        ProvincialBenchmarkRow uncategorized = new ProvincialBenchmarkRow(
                new LocalBenchmarkCitation(
                        UUID.randomUUID(), null, null, null, "MARKET_PRICE",
                        "Uncategorized machine", "Phnom Penh",
                        new BigDecimal("300.00"), new BigDecimal("600.00"), "set", "pilot", TODAY.minusDays(2)
                ),
                false,
                List.of()
        );
        // Matching regulatory fee only.
        ProvincialBenchmarkRow regulatoryFee = row(
                "REGULATORY_FEE", "Cafe", "កាហ្វេ", true,
                List.of("Food and beverage", "Cafe"), "Cafe hygiene permit", "Phnom Penh",
                "30.00", "50.00", "MISTI", TODAY.minusDays(2)
        );
        // Historical market price (2020-01-01).
        ProvincialBenchmarkRow historicalPrice = row(
                "MARKET_PRICE", "Cafe", "កាហ្វេ", true,
                List.of("Food and beverage", "Cafe"), "Old 2020 coffee cart", "Phnom Penh",
                "400.00", "700.00", "pilot", LocalDate.of(2020, 1, 1)
        );
        // Future verification date (must never be verified as current price).
        ProvincialBenchmarkRow futureDatedPrice = row(
                "MARKET_PRICE", "Cafe", "កាហ្វេ", true,
                List.of("Food and beverage", "Cafe"), "Future coffee machine", "Phnom Penh",
                "700.00", "1100.00", "pilot", TODAY.plusDays(15)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh",
                coffee,
                List.of(inactivePath, uncategorized, regulatoryFee, historicalPrice, futureDatedPrice),
                TODAY,
                MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.message()).isEqualTo("Data unavailable");
        assertThat(eval.assumptionLabel()).isEqualTo("SIMULATED_ASSUMPTIONS_ONLY");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.regulatoryFeeReferences()).hasSize(1);
        assertThat(eval.historicalReferences()).hasSize(1);
        assertThat(eval.historicalReferences().get(0).itemName()).isEqualTo("Old 2020 coffee cart");
        assertThat(eval.unverifiedFutureDateReferences()).hasSize(1);
        assertThat(eval.unverifiedFutureDateReferences().get(0).itemName()).isEqualTo("Future coffee machine");
    }

    @Test
    void aggregatesPartiallyAvailableAcrossMultipleRecommendationsWithDifferentCategories() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        ObjectNode clothing = FastApiV75TestFixtures.clothingRecommendation(objectMapper);

        ProvincialBenchmarkRow cafeBenchmark = row(
                "MARKET_PRICE", "Cafe", "កាហ្វេ", true,
                List.of("Food and beverage", "Cafe"), "Espresso brewer", "Phnom Penh",
                "500.00", "900.00", "pilot", TODAY.minusDays(4)
        );

        IdeaBenchmarkEvaluation coffeeEval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(cafeBenchmark), TODAY, MAX_AGE_DAYS
        );
        IdeaBenchmarkEvaluation clothingEval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", clothing, List.of(cafeBenchmark), TODAY, MAX_AGE_DAYS
        );

        assertThat(coffeeEval.status()).isEqualTo("AVAILABLE");
        assertThat(clothingEval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(clothingEval.verifiedMarketPrices()).isEmpty();

        TopLevelDisclosure aggregate = LocalBenchmarkRelevanceEvaluator.aggregateTopLevel(
                "Phnom Penh", List.of(coffeeEval, clothingEval)
        );
        assertThat(aggregate.status()).isEqualTo("PARTIALLY_AVAILABLE");
        assertThat(aggregate.localBenchmarksCount()).isEqualTo(1);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "Food and beverage",
            "FOOD AND BEVERAGE",
            "  Food   and   beverage  ",
            "Food & Beverage",
            "Food_and_beverage",
            "Food-and-beverage",
            "Food/and/beverage",
            "\uFF26\uFF4F\uFF4F\uFF44 \u200band beverage"
    })
    void excludesUnrelatedSiblingWhenSubcategoryDuplicatesBroadCategoryVariants(String duplicateSubcategory) {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        coffee.put("category", "Food and beverage");
        coffee.put("subcategory", duplicateSubcategory);

        ProvincialBenchmarkRow frozenShrimp = row(
                "MARKET_PRICE",
                "Seafood",
                "គ្រឿងសមុទ្រ",
                true,
                List.of("Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ", "Seafood", "គ្រឿងសមុទ្រ"),
                "Frozen shrimp",
                "Phnom Penh",
                "8.50",
                "12.00",
                "pilot",
                TODAY.minusDays(5)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(frozenShrimp), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.message()).isEqualTo("Data unavailable");
        assertThat(eval.assumptionLabel()).isEqualTo("SIMULATED_ASSUMPTIONS_ONLY");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.broadSectorContextBenchmarks()).isEmpty();
    }

    @Test
    void excludesUnrelatedDescendantInAnotherSectorWhenSubcategoryDuplicatesBroadCategory() {
        ObjectNode phoneRepair = FastApiV75TestFixtures.recommendation(
                objectMapper,
                "phone_repair_kiosk",
                "phone_repair",
                "Phone Repair Kiosk",
                "ហាងជួសជុលទូរស័ព្ទ",
                "Technology",
                "Technology",
                79.0,
                900.0,
                "Neighborhood smartphone repair service",
                "Check local repair tool supplier quotes"
        );
        ProvincialBenchmarkRow gamingKeyboard = row(
                "MARKET_PRICE",
                "Computer accessories",
                "គ្រឿងបន្លាស់កុំព្យូទ័រ",
                true,
                List.of("Technology", "Computer accessories"),
                "Gaming keyboard",
                "Phnom Penh",
                "35.00",
                "65.00",
                "pilot",
                TODAY.minusDays(4)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", phoneRepair, List.of(gamingKeyboard), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.broadSectorContextBenchmarks()).isEmpty();
    }

    @Test
    void preservesValidSpecificMatchAndExcludesSiblingWhenSubcategoryDuplicatesBroadCategory() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        coffee.put("category", "Food and beverage");
        coffee.put("subcategory", "Food and beverage");

        ProvincialBenchmarkRow cafeEquipment = row(
                "MARKET_PRICE",
                "Coffee Equipment",
                "ឧបករណ៍កាហ្វេ",
                true,
                List.of("Food and beverage", "Cafe", "Coffee Equipment"),
                "Espresso machine starter kit",
                "Phnom Penh",
                "650.00",
                "1200.00",
                "pilot",
                TODAY.minusDays(5)
        );
        ProvincialBenchmarkRow frozenShrimp = row(
                "MARKET_PRICE",
                "Seafood",
                "គ្រឿងសមុទ្រ",
                true,
                List.of("Food and beverage", "Seafood", "គ្រឿងសមុទ្រ"),
                "Frozen shrimp",
                "Phnom Penh",
                "8.50",
                "12.00",
                "pilot",
                TODAY.minusDays(5)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(cafeEquipment, frozenShrimp), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("AVAILABLE");
        assertThat(eval.verifiedMarketPrices())
                .extracting(LocalBenchmarkCitation::itemName)
                .containsExactly("Espresso machine starter kit");
    }

    @Test
    void keepsDirectBroadCategoryBenchmarkAsContextOnlyWhenSubcategoryDuplicatesBroadCategory() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        coffee.put("category", "Food and beverage");
        coffee.put("subcategory", "Food & Beverage");

        ProvincialBenchmarkRow directBroadRow = row(
                "MARKET_PRICE",
                "Food and beverage",
                "ម្ហូបអាហារ និងភេសជ្ជៈ",
                true,
                List.of("Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ"),
                "General food prep counter",
                "Phnom Penh",
                "80.00",
                "150.00",
                "pilot",
                TODAY.minusDays(3)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(directBroadRow), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.broadSectorContextBenchmarks())
                .extracting(LocalBenchmarkCitation::itemName)
                .containsExactly("General food prep counter");
    }

    @Test
    void handlesEmptySpecificTokenSetSafelyWhenAllCandidateFieldsNormalizeToBroadCategory() {
        ObjectNode degenerate = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        degenerate.put("category", "Food and beverage");
        degenerate.put("subcategory", "Food & Beverage");
        degenerate.put("business_id", "food_and_beverage");
        degenerate.put("taxonomy_id", "food-and-beverage");
        degenerate.put("business_name", "Food/and/beverage");
        degenerate.putNull("business_name_km");

        ProvincialBenchmarkRow frozenShrimp = row(
                "MARKET_PRICE",
                "Seafood",
                "គ្រឿងសមុទ្រ",
                true,
                List.of("Food and beverage", "Seafood"),
                "Frozen shrimp",
                "Phnom Penh",
                "8.50",
                "12.00",
                "pilot",
                TODAY.minusDays(5)
        );
        ProvincialBenchmarkRow directBroadRow = row(
                "MARKET_PRICE",
                "Food and beverage",
                "ម្ហូបអាហារ និងភេសជ្ជៈ",
                true,
                List.of("Food and beverage"),
                "General kitchen table",
                "Phnom Penh",
                "80.00",
                "150.00",
                "pilot",
                TODAY.minusDays(5)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", degenerate, List.of(frozenShrimp, directBroadRow), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.message()).isEqualTo("Data unavailable");
        assertThat(eval.assumptionLabel()).isEqualTo("SIMULATED_ASSUMPTIONS_ONLY");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.broadSectorContextBenchmarks())
                .extracting(LocalBenchmarkCitation::itemName)
                .containsExactly("General kitchen table");
    }

    @Test
    void preventsBroadCategoryPromotionForEquivalentKhmerBroadCategoryAndSubcategory() {
        ObjectNode coffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        coffee.put("category", "ម្ហូបអាហារ និងភេសជ្ជៈ");
        coffee.put("subcategory", "ម្ហូប\u200bអាហារ និងភេសជ្ជៈ");

        ProvincialBenchmarkRow khmerSeafood = row(
                "MARKET_PRICE",
                "Seafood",
                "គ្រឿងសមុទ្រ",
                true,
                List.of("ម្ហូបអាហារ និងភេសជ្ជៈ", "គ្រឿងសមុទ្រ"),
                "Frozen shrimp",
                "Phnom Penh",
                "8.50",
                "12.00",
                "pilot",
                TODAY.minusDays(5)
        );

        IdeaBenchmarkEvaluation eval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                "Phnom Penh", coffee, List.of(khmerSeafood), TODAY, MAX_AGE_DAYS
        );

        assertThat(eval.status()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(eval.verifiedMarketPrices()).isEmpty();
        assertThat(eval.broadSectorContextBenchmarks()).isEmpty();
    }

    private ProvincialBenchmarkRow row(
            String type,
            String categoryEn,
            String categoryKm,
            boolean pathActive,
            List<String> lineage,
            String itemName,
            String province,
            String minUsd,
            String maxUsd,
            String sourceOrg,
            LocalDate verifiedAt
    ) {
        return new ProvincialBenchmarkRow(
                new LocalBenchmarkCitation(
                        UUID.randomUUID(),
                        UUID.randomUUID(),
                        categoryEn,
                        categoryKm,
                        type,
                        itemName,
                        province,
                        new BigDecimal(minUsd),
                        new BigDecimal(maxUsd),
                        "set",
                        sourceOrg,
                        verifiedAt
                ),
                pathActive,
                lineage
        );
    }
}
