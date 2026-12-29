package com.smartrobor.backend.ai.validation;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.support.FastApiV75TestFixtures;
import java.util.List;
import java.util.stream.IntStream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.node.ArrayNode;
import tools.jackson.databind.node.ObjectNode;

/**
 * Permanent adversarial regression tests for R2 (cardinality vs status), R3 (risk_assessment &
 * eligibility_status), R4 (Stage 10 strict integer coercion), and R5 (empty_result_guidance).
 */
class FastApiV75ResponseValidatorTest {

    private final ObjectMapper objectMapper = new ObjectMapper();
    private final FastApiV75ResponseValidator validator = new FastApiV75ResponseValidator();

    // =========================================================================
    // R2: Recommendation status vs exact requestedTopN cardinality matrix
    // =========================================================================

    @ParameterizedTest
    @CsvSource({
            "1, 1, RECOMMENDATIONS_AVAILABLE, true",
            "2, 2, RECOMMENDATIONS_AVAILABLE, true",
            "3, 3, RECOMMENDATIONS_AVAILABLE, true",
            "3, 1, PARTIAL_RECOMMENDATIONS, true",
            "3, 2, PARTIAL_RECOMMENDATIONS, true",
            "5, 3, PARTIAL_RECOMMENDATIONS, true",
            "3, 1, RECOMMENDATIONS_AVAILABLE, false",
            "3, 2, RECOMMENDATIONS_AVAILABLE, false",
            "3, 3, PARTIAL_RECOMMENDATIONS, false",
            "3, 0, PARTIAL_RECOMMENDATIONS, false",
            "3, 4, RECOMMENDATIONS_AVAILABLE, false",
            "1, 1, PARTIAL_RECOMMENDATIONS, false",
            "3, 0, RECOMMENDATIONS_AVAILABLE, false",
            "3, 1, NO_AFFORDABLE_BUSINESS, false"
    })
    void enforcesExactCardinalityRulesForRecommendationStatuses(
            int requestedTopN,
            int returnedCount,
            String status,
            boolean shouldPass
    ) {
        List<ObjectNode> recs = buildDistinctRecommendations(returnedCount);
        ObjectNode payload = FastApiV75TestFixtures.recommendResponse(objectMapper, status, requestedTopN, recs);

        if (shouldPass) {
            assertThatCode(() -> validator.validateRecommendResponse(payload, requestedTopN))
                    .doesNotThrowAnyException();
        } else {
            assertThatThrownBy(() -> validator.validateRecommendResponse(payload, requestedTopN))
                    .isInstanceOf(BadGatewayException.class);
        }
    }

    @Test
    void rejectsInconsistentUpstreamRequestedCountOrReturnedCount() {
        ObjectNode mismatchedRequested = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 3, buildDistinctRecommendations(3)
        );
        mismatchedRequested.put("requested_count", 5);
        assertThatThrownBy(() -> validator.validateRecommendResponse(mismatchedRequested, 3))
                .isInstanceOf(BadGatewayException.class);

        ObjectNode mismatchedReturned = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 3, buildDistinctRecommendations(3)
        );
        mismatchedReturned.put("returned_count", 2);
        assertThatThrownBy(() -> validator.validateRecommendResponse(mismatchedReturned, 3))
                .isInstanceOf(BadGatewayException.class);
    }

    // =========================================================================
    // R3: Mandatory eligibility_status and risk_assessment validation
    // =========================================================================

    @Test
    void rejectsMissingNullBlankOrNonEligibleEligibilityStatus() {
        ObjectNode missing = singleValidResponse();
        ((ObjectNode) missing.get("recommendations").get(0)).remove("eligibility_status");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missing, 1))
                .isInstanceOf(BadGatewayException.class)
                .hasMessageContaining("eligibility_status");

        ObjectNode nullStatus = singleValidResponse();
        ((ObjectNode) nullStatus.get("recommendations").get(0)).putNull("eligibility_status");
        assertThatThrownBy(() -> validator.validateRecommendResponse(nullStatus, 1))
                .isInstanceOf(BadGatewayException.class);

        for (String badStatus : List.of("", "   ", "INELIGIBLE", "CONDITIONALLY_ELIGIBLE", "INSUFFICIENT_INFORMATION")) {
            ObjectNode invalid = singleValidResponse();
            ((ObjectNode) invalid.get("recommendations").get(0)).put("eligibility_status", badStatus);
            assertThatThrownBy(() -> validator.validateRecommendResponse(invalid, 1))
                    .isInstanceOf(BadGatewayException.class);
        }
    }

    @Test
    void rejectsEmptyOrMalformedRiskAssessmentAndAllowsValidEmptyTopRisks() {
        // Missing risk_assessment
        ObjectNode missingRisk = singleValidResponse();
        ((ObjectNode) missingRisk.get("recommendations").get(0)).remove("risk_assessment");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingRisk, 1))
                .isInstanceOf(BadGatewayException.class);

        // Null risk_assessment
        ObjectNode nullRisk = singleValidResponse();
        ((ObjectNode) nullRisk.get("recommendations").get(0)).putNull("risk_assessment");
        assertThatThrownBy(() -> validator.validateRecommendResponse(nullRisk, 1))
                .isInstanceOf(BadGatewayException.class);

        // Codex Case A: empty risk_assessment object {}
        ObjectNode emptyRisk = singleValidResponse();
        ((ObjectNode) emptyRisk.get("recommendations").get(0)).set("risk_assessment", objectMapper.createObjectNode());
        assertThatThrownBy(() -> validator.validateRecommendResponse(emptyRisk, 1))
                .isInstanceOf(BadGatewayException.class);

        // Missing business_risk_summary
        ObjectNode missingBiz = singleValidResponse();
        ((ObjectNode) missingBiz.get("recommendations").get(0).get("risk_assessment")).remove("business_risk_summary");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingBiz, 1))
                .isInstanceOf(BadGatewayException.class);

        // Missing data_uncertainty_summary
        ObjectNode missingUnc = singleValidResponse();
        ((ObjectNode) missingUnc.get("recommendations").get(0).get("risk_assessment")).remove("data_uncertainty_summary");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingUnc, 1))
                .isInstanceOf(BadGatewayException.class);

        // Missing overall_level
        ObjectNode missingOverall = singleValidResponse();
        ((ObjectNode) missingOverall.get("recommendations").get(0).get("risk_assessment").get("business_risk_summary"))
                .remove("overall_level");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingOverall, 1))
                .isInstanceOf(BadGatewayException.class);

        // Unsupported overall_level
        ObjectNode badLevel = singleValidResponse();
        ((ObjectNode) badLevel.get("recommendations").get(0).get("risk_assessment").get("data_uncertainty_summary"))
                .put("overall_level", "CRITICAL_BOGUS");
        assertThatThrownBy(() -> validator.validateRecommendResponse(badLevel, 1))
                .isInstanceOf(BadGatewayException.class);

        // Invalid top_risks type (object instead of array)
        ObjectNode badTopRisksType = singleValidResponse();
        ((ObjectNode) badTopRisksType.get("recommendations").get(0).get("risk_assessment"))
                .set("top_risks", objectMapper.createObjectNode());
        assertThatThrownBy(() -> validator.validateRecommendResponse(badTopRisksType, 1))
                .isInstanceOf(BadGatewayException.class);

        // Malformed top_risks item (missing level)
        ObjectNode badTopRiskItem = singleValidResponse();
        ArrayNode brokenRisks = objectMapper.createArrayNode();
        ObjectNode incompleteRisk = objectMapper.createObjectNode();
        incompleteRisk.put("category", "competition_risk");
        brokenRisks.add(incompleteRisk);
        ((ObjectNode) badTopRiskItem.get("recommendations").get(0).get("risk_assessment")).set("top_risks", brokenRisks);
        assertThatThrownBy(() -> validator.validateRecommendResponse(badTopRiskItem, 1))
                .isInstanceOf(BadGatewayException.class);

        // Unsupported top_risks item level
        ObjectNode unsupportedItemLevel = singleValidResponse();
        ((ObjectNode) unsupportedItemLevel.get("recommendations").get(0).get("risk_assessment").get("top_risks").get(0))
                .put("level", "EXTREME");
        assertThatThrownBy(() -> validator.validateRecommendResponse(unsupportedItemLevel, 1))
                .isInstanceOf(BadGatewayException.class);

        // Valid empty top_risks array (permitted by engine.py when no items are HIGH/MODERATE)
        ObjectNode validEmptyTopRisks = singleValidResponse();
        ((ObjectNode) validEmptyTopRisks.get("recommendations").get(0).get("risk_assessment"))
                .set("top_risks", objectMapper.createArrayNode());
        assertThatCode(() -> validator.validateRecommendResponse(validEmptyTopRisks, 1))
                .doesNotThrowAnyException();

        // Mixed valid + invalid recommendation in multi-item batch fails atomically
        ObjectNode mixedBatch = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 2, buildDistinctRecommendations(2)
        );
        ((ObjectNode) mixedBatch.get("recommendations").get(1)).set("risk_assessment", objectMapper.createObjectNode());
        assertThatThrownBy(() -> validator.validateRecommendResponse(mixedBatch, 2))
                .isInstanceOf(BadGatewayException.class);
    }

    // =========================================================================
    // R4: Stage 10 scientific validation & strict integer zero check
    // =========================================================================

    @ParameterizedTest
    @ValueSource(strings = {
            "1",
            "-1",
            "0.9",
            "-0.9",
            "0.0",
            "\"0\"",
            "true",
            "false",
            "null",
            "4294967296",
            "18446744073709551616",
            "999999999999999999999999999999"
    })
    void rejectsNonZeroDecimalStringBooleanNullAndOverflowUnsupportedProbabilityClaims(String claimsJson) {
        ObjectNode payload = singleValidResponse();
        JsonNode badClaims = objectMapper.readTree(claimsJson);
        ((ObjectNode) payload.get("stage_10_validation")).set("unsupported_probability_claims", badClaims);

        assertThatThrownBy(() -> validator.validateRecommendResponse(payload, 1))
                .isInstanceOf(BadGatewayException.class);
    }

    @Test
    void enforcesMandatoryStage10ObjectAndFieldsWhileAllowingNullableEmptyResultMetrics() {
        // Missing stage_10_validation object
        ObjectNode missingStage10 = singleValidResponse();
        missingStage10.remove("stage_10_validation");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingStage10, 1))
                .isInstanceOf(BadGatewayException.class);

        // stage_10_validation passed=false
        ObjectNode failedPassed = singleValidResponse();
        ((ObjectNode) failedPassed.get("stage_10_validation")).put("passed", false);
        assertThatThrownBy(() -> validator.validateRecommendResponse(failedPassed, 1))
                .isInstanceOf(BadGatewayException.class);

        // stage_10_validation passed="true" (wrong type)
        ObjectNode stringPassed = singleValidResponse();
        ((ObjectNode) stringPassed.get("stage_10_validation")).put("passed", "true");
        assertThatThrownBy(() -> validator.validateRecommendResponse(stringPassed, 1))
                .isInstanceOf(BadGatewayException.class);

        // claim_level_evidence_verified=false
        ObjectNode unverifiedClaims = singleValidResponse();
        ((ObjectNode) unverifiedClaims.get("stage_10_validation")).put("claim_level_evidence_verified", false);
        assertThatThrownBy(() -> validator.validateRecommendResponse(unverifiedClaims, 1))
                .isInstanceOf(BadGatewayException.class);

        // hard_constraint_compliance < 1.0
        ObjectNode badHardCompliance = singleValidResponse();
        ((ObjectNode) badHardCompliance.get("stage_10_validation")).put("hard_constraint_compliance", 0.5);
        assertThatThrownBy(() -> validator.validateRecommendResponse(badHardCompliance, 1))
                .isInstanceOf(BadGatewayException.class);

        // Non-empty recommendations require non-null budget_constraint_compliance == 1.0
        ObjectNode nullBudgetOnNonEmpty = singleValidResponse();
        ((ObjectNode) nullBudgetOnNonEmpty.get("stage_10_validation")).putNull("budget_constraint_compliance");
        assertThatThrownBy(() -> validator.validateRecommendResponse(nullBudgetOnNonEmpty, 1))
                .isInstanceOf(BadGatewayException.class);

        // Valid empty-result response allows null budget_constraint_compliance and duplicate_rate per engine.py
        ObjectNode validEmpty = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        assertThatCode(() -> validator.validateRecommendResponse(validEmpty, 3))
                .doesNotThrowAnyException();
    }

    // =========================================================================
    // R5: Empty-result guidance validation across all 4 empty statuses
    // =========================================================================

    @ParameterizedTest
    @ValueSource(strings = {
            "NO_AFFORDABLE_BUSINESS",
            "CLARIFICATION_REQUIRED",
            "CONSTRAINT_CONFLICT",
            "INSUFFICIENT_EVIDENCE"
    })
    void acceptsAllLegitimateEmptyResultWorkflowsMatchingPythonV75Contract(String emptyStatus) {
        ObjectNode validEmpty = FastApiV75TestFixtures.recommendResponse(objectMapper, emptyStatus, 3, List.of());
        assertThatCode(() -> validator.validateRecommendResponse(validEmpty, 3))
                .doesNotThrowAnyException();
    }

    @Test
    void rejectsEmptyMissingMismatchedOrMalformedEmptyResultGuidance() {
        // Codex defect: empty_result_guidance = {}
        ObjectNode emptyGuidanceObj = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        emptyGuidanceObj.set("empty_result_guidance", objectMapper.createObjectNode());
        assertThatThrownBy(() -> validator.validateRecommendResponse(emptyGuidanceObj, 3))
                .isInstanceOf(BadGatewayException.class);

        // Missing empty_result_guidance
        ObjectNode missingGuidance = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        missingGuidance.remove("empty_result_guidance");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingGuidance, 3))
                .isInstanceOf(BadGatewayException.class);

        // Null empty_result_guidance
        ObjectNode nullGuidance = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        nullGuidance.putNull("empty_result_guidance");
        assertThatThrownBy(() -> validator.validateRecommendResponse(nullGuidance, 3))
                .isInstanceOf(BadGatewayException.class);

        // Array instead of object
        ObjectNode arrayGuidance = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        arrayGuidance.set("empty_result_guidance", objectMapper.createArrayNode());
        assertThatThrownBy(() -> validator.validateRecommendResponse(arrayGuidance, 3))
                .isInstanceOf(BadGatewayException.class);

        // Missing guidance.status
        ObjectNode missingStatus = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        ((ObjectNode) missingStatus.get("empty_result_guidance")).remove("status");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingStatus, 3))
                .isInstanceOf(BadGatewayException.class);

        // Mismatched guidance.status
        ObjectNode mismatchedStatus = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        ((ObjectNode) mismatchedStatus.get("empty_result_guidance")).put("status", "CONSTRAINT_CONFLICT");
        assertThatThrownBy(() -> validator.validateRecommendResponse(mismatchedStatus, 3))
                .isInstanceOf(BadGatewayException.class);

        // Missing reason_en on NO_AFFORDABLE_BUSINESS
        ObjectNode missingReasonEn = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        ((ObjectNode) missingReasonEn.get("empty_result_guidance")).remove("reason_en");
        assertThatThrownBy(() -> validator.validateRecommendResponse(missingReasonEn, 3))
                .isInstanceOf(BadGatewayException.class);

        // Blank reason_km on CLARIFICATION_REQUIRED
        ObjectNode blankReasonKm = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "CLARIFICATION_REQUIRED", 3, List.of()
        );
        ((ObjectNode) blankReasonKm.get("empty_result_guidance")).put("reason_km", "   ");
        assertThatThrownBy(() -> validator.validateRecommendResponse(blankReasonKm, 3))
                .isInstanceOf(BadGatewayException.class);

        // Wrong JSON type for reason_en
        ObjectNode wrongReasonType = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "CONSTRAINT_CONFLICT", 3, List.of()
        );
        ((ObjectNode) wrongReasonType.get("empty_result_guidance")).put("reason_en", 12345);
        assertThatThrownBy(() -> validator.validateRecommendResponse(wrongReasonType, 3))
                .isInstanceOf(BadGatewayException.class);

        // Empty suggested_next_actions_en on NO_AFFORDABLE_BUSINESS
        ObjectNode emptyNextActions = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        ((ObjectNode) emptyNextActions.get("empty_result_guidance"))
                .set("suggested_next_actions_en", objectMapper.createArrayNode());
        assertThatThrownBy(() -> validator.validateRecommendResponse(emptyNextActions, 3))
                .isInstanceOf(BadGatewayException.class);

        // INSUFFICIENT_EVIDENCE with NO guidance text at all (no reason and no clarification_question) -> 502
        ObjectNode hollowInsufficient = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "INSUFFICIENT_EVIDENCE", 3, List.of()
        );
        ObjectNode g = (ObjectNode) hollowInsufficient.get("empty_result_guidance");
        g.remove("clarification_question_en");
        g.remove("clarification_question_km");
        assertThatThrownBy(() -> validator.validateRecommendResponse(hollowInsufficient, 3))
                .isInstanceOf(BadGatewayException.class);
    }

    private ObjectNode singleValidResponse() {
        return FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 1, List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
    }

    private List<ObjectNode> buildDistinctRecommendations(int count) {
        return IntStream.range(0, count)
                .mapToObj(i -> FastApiV75TestFixtures.recommendation(
                        objectMapper,
                        "business_" + i,
                        "tax_" + i,
                        "Business Idea " + i,
                        "គំនិតអាជីវកម្ម " + i,
                        "Service",
                        "Subcategory " + i,
                        80.0 - i,
                        1000.0,
                        "Valid explanation " + i,
                        "Collect 3 quotes"
                ))
                .toList();
    }
}
