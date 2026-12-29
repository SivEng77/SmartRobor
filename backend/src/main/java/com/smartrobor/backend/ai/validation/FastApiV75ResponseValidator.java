package com.smartrobor.backend.ai.validation;

import com.smartrobor.backend.common.exception.BadGatewayException;
import java.math.BigInteger;
import java.util.HashSet;
import java.util.Set;
import org.springframework.stereotype.Component;
import tools.jackson.databind.JsonNode;

/**
 * Enforces the SmartRobor FastAPI V7.5 recommendation response schema and thesis scientific
 * invariants (H3, M1, R2, R3, R4, R5) before any recommendation is mapped or persisted.
 *
 * Contract references:
 * - machine_learning/src/v7_5/engine.py (recommend_v75, evaluate_single_candidate_v75, Stage 10, empty_result_guidance)
 * - machine_learning/src/v7_5/risk_compare_plan.py (business_risk_summary, data_uncertainty_summary, top_risks)
 *
 * Any malformed payload or scientific invariant breach fails atomically with HTTP 502 Bad Gateway
 * so invalid or contradictory upstream claims are never silently defaulted or persisted.
 */
@Component
public class FastApiV75ResponseValidator {

    // Exact RECOMMENDATION_STATUSES tuple from machine_learning/src/v7_5/engine.py.
    public static final String STATUS_RECOMMENDATIONS_AVAILABLE = "RECOMMENDATIONS_AVAILABLE";
    public static final String STATUS_PARTIAL_RECOMMENDATIONS = "PARTIAL_RECOMMENDATIONS";
    public static final String STATUS_CLARIFICATION_REQUIRED = "CLARIFICATION_REQUIRED";
    public static final String STATUS_NO_AFFORDABLE_BUSINESS = "NO_AFFORDABLE_BUSINESS";
    public static final String STATUS_CONSTRAINT_CONFLICT = "CONSTRAINT_CONFLICT";
    public static final String STATUS_INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE";

    public static final Set<String> EMPTY_STATUSES = Set.of(
            STATUS_CLARIFICATION_REQUIRED,
            STATUS_NO_AFFORDABLE_BUSINESS,
            STATUS_CONSTRAINT_CONFLICT,
            STATUS_INSUFFICIENT_EVIDENCE
    );

    // Statuses where engine.py unconditionally sets bilingual reason_en/km and suggested_next_actions_en/km.
    public static final Set<String> EMPTY_STATUSES_REQUIRING_BILINGUAL_GUIDANCE = Set.of(
            STATUS_CLARIFICATION_REQUIRED,
            STATUS_NO_AFFORDABLE_BUSINESS,
            STATUS_CONSTRAINT_CONFLICT
    );

    public static final Set<String> VALID_STATUSES = Set.of(
            STATUS_RECOMMENDATIONS_AVAILABLE,
            STATUS_PARTIAL_RECOMMENDATIONS,
            STATUS_CLARIFICATION_REQUIRED,
            STATUS_NO_AFFORDABLE_BUSINESS,
            STATUS_CONSTRAINT_CONFLICT,
            STATUS_INSUFFICIENT_EVIDENCE
    );

    // Exact summary levels from machine_learning/src/v7_5/risk_compare_plan.py.
    private static final Set<String> VALID_SUMMARY_RISK_LEVELS = Set.of("LOW", "MODERATE", "HIGH");
    private static final Set<String> VALID_ITEM_RISK_LEVELS = Set.of(
            "LOW", "MODERATE", "HIGH", "INSUFFICIENT_EVIDENCE"
    );
    private static final Set<String> VALID_RISK_TYPES = Set.of("BUSINESS_RISK", "DATA_UNCERTAINTY");

    private static final double COMPLIANCE_TOLERANCE = 1e-9;

    public void validateRecommendResponse(JsonNode root, int requestedTopN) {
        if (requestedTopN < 1) {
            throw new BadGatewayException("Invalid requestedTopN for AI response validation");
        }
        if (root == null || !root.isObject()) {
            throw new BadGatewayException("AI service returned a null or non-object response");
        }

        // Top-level contract identity fields required by engine.py.
        requireNonBlankString(root, "version", "root");
        requireNonBlankString(root, "engine", "root");
        String status = requireNonBlankString(root, "recommendation_status", "root");
        if (!VALID_STATUSES.contains(status)) {
            throw new BadGatewayException("AI service returned unsupported recommendation_status: '" + status + "'");
        }

        // Mandatory top-level scientific invariants: profitability ML is disabled and disclaimer is required.
        requireStrictFalseBoolean(root, "profitability_prediction_enabled", "root");
        requireNonBlankString(root, "disclaimer", "root");
        rejectIfNonNull(root, "predicted_profitability", "root");
        if (root.has("suitability_is_probability")) {
            requireStrictFalseBoolean(root, "suitability_is_probability", "root");
        }

        validateOptionalString(root, "guidance_en", "root");
        validateOptionalString(root, "guidance_km", "root");

        if (!root.has("recommendations") || !root.get("recommendations").isArray()) {
            throw new BadGatewayException("AI service response is missing required 'recommendations' array");
        }
        JsonNode recommendations = root.get("recommendations");
        int count = recommendations.size();

        // R2: Validate optional upstream count metadata and exact status-vs-cardinality rules from engine.py.
        if (root.has("requested_count")) {
            BigInteger upstreamRequested = requireStrictIntegralNumber(root, "requested_count", "root");
            if (!upstreamRequested.equals(BigInteger.valueOf(requestedTopN))) {
                throw new BadGatewayException(
                        "AI service requested_count (" + upstreamRequested
                                + ") does not match requested topN (" + requestedTopN + ")"
                );
            }
        }
        if (root.has("returned_count")) {
            BigInteger upstreamReturned = requireStrictIntegralNumber(root, "returned_count", "root");
            if (!upstreamReturned.equals(BigInteger.valueOf(count))) {
                throw new BadGatewayException(
                        "AI service returned_count (" + upstreamReturned
                                + ") does not match recommendations array length (" + count + ")"
                );
            }
        }

        validateStatusCardinality(status, count, requestedTopN);

        // R4: Validate mandatory Stage 10 scientific validation block with strict JSON numeric checks.
        validateStage10Validation(root, count > 0);

        // R5: Validate empty_result_guidance against the actual Python V7.5 contract for each status.
        validateEmptyResultGuidance(root, status);

        // R3 & M1: Validate every recommendation item atomically so partial/malformed batches persist nothing.
        Set<String> seenBusinessIds = new HashSet<>();
        for (int i = 0; i < count; i++) {
            validateRecommendationItem(recommendations.get(i), i, seenBusinessIds);
        }
    }

    private void validateStatusCardinality(String status, int count, int requestedTopN) {
        if (count > requestedTopN) {
            throw new BadGatewayException(
                    "AI service returned " + count + " recommendations, exceeding requested topN (" + requestedTopN + ")"
            );
        }
        if (STATUS_RECOMMENDATIONS_AVAILABLE.equals(status)) {
            if (count != requestedTopN) {
                throw new BadGatewayException(
                        "AI service reported RECOMMENDATIONS_AVAILABLE with " + count
                                + " recommendation(s), but requested topN was " + requestedTopN
                );
            }
            return;
        }
        if (STATUS_PARTIAL_RECOMMENDATIONS.equals(status)) {
            if (count <= 0 || count >= requestedTopN) {
                throw new BadGatewayException(
                        "AI service reported PARTIAL_RECOMMENDATIONS with invalid count " + count
                                + " for requested topN " + requestedTopN
                );
            }
            return;
        }
        if (EMPTY_STATUSES.contains(status) && count != 0) {
            throw new BadGatewayException(
                    "AI service reported '" + status + "' but returned " + count + " recommendation(s)"
            );
        }
    }

    /**
     * Enforces machine_learning/src/v7_5/engine.py Stage 10 factual/scientific validation gate (R4).
     * Uses strict JSON integral BigInteger comparison for unsupported_probability_claims so decimal
     * values (0.9, 0.0), strings ("0"), booleans, nulls, and 32/64-bit overflows (4294967296) can
     * never coerce to zero.
     */
    private void validateStage10Validation(JsonNode root, boolean hasRecommendations) {
        if (!root.has("stage_10_validation") || !root.get("stage_10_validation").isObject()) {
            throw new BadGatewayException("AI service response is missing required 'stage_10_validation' object");
        }
        JsonNode stage10 = root.get("stage_10_validation");
        String scope = "stage_10_validation";

        requireStrictTrueBoolean(stage10, "passed", scope);
        requireStrictTrueBoolean(stage10, "claim_level_evidence_verified", scope);

        BigInteger unsupportedClaims = requireStrictIntegralNumber(stage10, "unsupported_probability_claims", scope);
        if (!unsupportedClaims.equals(BigInteger.ZERO)) {
            throw new BadGatewayException(
                    "AI service violated Stage 10 scientific invariant: unsupported_probability_claims must be 0"
            );
        }

        requireExactNumber(stage10, "hard_constraint_compliance", 1.0, scope);

        if (hasRecommendations) {
            requireExactNumber(stage10, "budget_constraint_compliance", 1.0, scope);
            if (stage10.has("duplicate_rate")) {
                requireExactNumber(stage10, "duplicate_rate", 0.0, scope);
            }
        } else {
            // engine.py explicitly emits null for budget_constraint_compliance and duplicate_rate when empty.
            if (stage10.hasNonNull("budget_constraint_compliance")) {
                requireExactNumber(stage10, "budget_constraint_compliance", 1.0, scope);
            }
            if (stage10.hasNonNull("duplicate_rate")) {
                requireExactNumber(stage10, "duplicate_rate", 0.0, scope);
            }
        }
    }

    /**
     * Validates empty_result_guidance against engine.py lines 982-1105 (R5).
     * CLARIFICATION_REQUIRED, NO_AFFORDABLE_BUSINESS, and CONSTRAINT_CONFLICT always provide bilingual
     * reasons and next actions; INSUFFICIENT_EVIDENCE may leave reason_en/km null and next actions empty
     * in engine.py while supplying clarification_question_en/km, so at least one guidance text is required.
     */
    private void validateEmptyResultGuidance(JsonNode root, String status) {
        boolean isEmptyStatus = EMPTY_STATUSES.contains(status);
        if (!root.has("empty_result_guidance") || root.get("empty_result_guidance").isNull()) {
            if (isEmptyStatus) {
                throw new BadGatewayException(
                        "AI service empty-result status '" + status
                                + "' is missing required 'empty_result_guidance' object"
                );
            }
            return;
        }

        JsonNode guidance = root.get("empty_result_guidance");
        if (!guidance.isObject()) {
            throw new BadGatewayException("AI service field 'empty_result_guidance' must be a JSON object");
        }

        String scope = "empty_result_guidance";
        if (!isEmptyStatus) {
            if (guidance.hasNonNull("status")) {
                String guidanceStatus = requireNonBlankString(guidance, "status", scope);
                if (!status.equals(guidanceStatus)) {
                    throw new BadGatewayException(
                            "AI service empty_result_guidance.status does not match recommendation_status"
                    );
                }
            }
            validateOptionalEmptyGuidanceFieldTypes(guidance, scope);
            return;
        }

        if (guidance.isEmpty()) {
            throw new BadGatewayException("AI service returned an empty 'empty_result_guidance' object");
        }

        String guidanceStatus = requireNonBlankString(guidance, "status", scope);
        if (!EMPTY_STATUSES.contains(guidanceStatus) || !status.equals(guidanceStatus)) {
            throw new BadGatewayException(
                    "AI service empty_result_guidance.status ('" + guidanceStatus
                            + "') must match empty recommendation_status ('" + status + "')"
            );
        }

        if (EMPTY_STATUSES_REQUIRING_BILINGUAL_GUIDANCE.contains(status)) {
            requireNonBlankString(guidance, "reason_en", scope);
            requireNonBlankString(guidance, "reason_km", scope);
            requireNonEmptyStringArray(guidance, "suggested_next_actions_en", scope);
            requireNonEmptyStringArray(guidance, "suggested_next_actions_km", scope);
        } else {
            // INSUFFICIENT_EVIDENCE: allow nullable reasons and empty action lists per engine.py,
            // but reject blank strings, wrong JSON types, or hollow guidance with no actionable prompt.
            String reasonEn = validateOptionalNonBlankString(guidance, "reason_en", scope);
            String reasonKm = validateOptionalNonBlankString(guidance, "reason_km", scope);
            String clarEn = validateOptionalNonBlankString(guidance, "clarification_question_en", scope);
            String clarKm = validateOptionalNonBlankString(guidance, "clarification_question_km", scope);
            validateOptionalNonBlankStringArray(guidance, "suggested_next_actions_en", scope);
            validateOptionalNonBlankStringArray(guidance, "suggested_next_actions_km", scope);
            if (reasonEn == null && reasonKm == null && clarEn == null && clarKm == null) {
                throw new BadGatewayException(
                        "AI service INSUFFICIENT_EVIDENCE empty_result_guidance contains no reason or clarification guidance"
                );
            }
        }

        validateOptionalEmptyGuidanceFieldTypes(guidance, scope);
    }

    private void validateOptionalEmptyGuidanceFieldTypes(JsonNode guidance, String scope) {
        validateOptionalNonBlankString(guidance, "clarification_question_en", scope);
        validateOptionalNonBlankString(guidance, "clarification_question_km", scope);
        validateOptionalNonBlankString(guidance, "existing_resources_savings_hint", scope);
        validateOptionalNonNegativeNumber(guidance, "available_capital_usd", scope);
        validateOptionalNonNegativeNumber(guidance, "emergency_reserve_protected_usd", scope);
        validateOptionalNonNegativeNumber(guidance, "min_additional_capital_usd", scope);
        validateOptionalObject(guidance, "active_constraints", scope);
        validateOptionalStringArray(guidance, "missing_information", scope);

        if (guidance.hasNonNull("conditional_alternatives")) {
            JsonNode alternatives = guidance.get("conditional_alternatives");
            if (!alternatives.isArray()) {
                throw new BadGatewayException("AI service " + scope + ".conditional_alternatives must be a JSON array");
            }
            for (int i = 0; i < alternatives.size(); i++) {
                if (alternatives.get(i) == null || !alternatives.get(i).isObject()) {
                    throw new BadGatewayException(
                            "AI service " + scope + ".conditional_alternatives[" + i + "] must be a JSON object"
                    );
                }
            }
        }

        if (guidance.hasNonNull("safety_guarantees")) {
            JsonNode guarantees = guidance.get("safety_guarantees");
            if (!guarantees.isObject()) {
                throw new BadGatewayException("AI service " + scope + ".safety_guarantees must be a JSON object");
            }
            String gScope = scope + ".safety_guarantees";
            for (String flag : new String[]{
                    "emergency_reserve_reduced",
                    "budget_inflated",
                    "conditional_promoted_to_eligible",
                    "borrowing_recommended_automatically"
            }) {
                if (guarantees.has(flag)) {
                    requireStrictFalseBoolean(guarantees, flag, gScope);
                }
            }
        }
    }

    private void validateRecommendationItem(JsonNode rec, int index, Set<String> seenBusinessIds) {
        String scope = "recommendations[" + index + "]";
        if (rec == null || !rec.isObject()) {
            throw new BadGatewayException("AI service " + scope + " must be a JSON object");
        }

        String businessId = requireNonBlankString(rec, "business_id", scope);
        if (!seenBusinessIds.add(businessId)) {
            throw new BadGatewayException("AI service returned duplicate business_id '" + businessId + "'");
        }

        // Require at least one valid upstream business name (EN or KM); never fabricate placeholder titles.
        String nameEn = validateOptionalString(rec, "business_name", scope);
        String nameKm = validateOptionalString(rec, "business_name_km", scope);
        if (nameEn == null && nameKm == null) {
            throw new BadGatewayException(
                    "AI service " + scope + " is missing required business_name / business_name_km identity"
            );
        }

        requireNonBlankString(rec, "category", scope);
        validateOptionalString(rec, "taxonomy_id", scope);
        validateOptionalString(rec, "subcategory", scope);
        validateOptionalString(rec, "business_model", scope);
        validateOptionalString(rec, "operating_configuration", scope);
        validateOptionalString(rec, "financial_feasibility_status", scope);

        // R3: eligibility_status is mandatory and strictly ELIGIBLE inside recommendations[] (Stage 8).
        String eligibility = requireNonBlankString(rec, "eligibility_status", scope);
        if (!"ELIGIBLE".equals(eligibility)) {
            throw new BadGatewayException(
                    "AI service " + scope + " must have eligibility_status='ELIGIBLE' (got '" + eligibility + "')"
            );
        }

        // Per-recommendation scientific invariants enforced by engine.py Stage 10.
        requireNumberInRange(rec, "suitability_score", 0.0, 100.0, scope);
        requireStrictFalseBoolean(rec, "suitability_is_probability", scope);
        requireStrictFalseBoolean(rec, "profitability_prediction_enabled", scope);
        rejectIfNonNull(rec, "predicted_profitability", scope);
        requireNonBlankString(rec, "suitability_disclaimer", scope);

        if (rec.hasNonNull("evidence_coverage_pct")) {
            requireNumberInRange(rec, "evidence_coverage_pct", 0.0, 100.0, scope);
        }

        validateOptionalObject(rec, "financial_feasibility", scope);
        validateOptionalObject(rec, "market_and_location", scope);

        // R3: Validate mandatory risk_assessment structure required for SP1-05 idea/risk comparison.
        validateRiskAssessment(rec, scope);

        validateOptionalStringArray(rec, "negative_factors", scope);
        validateOptionalStringArray(rec, "missing_information", scope);
        validateOptionalStringArray(rec, "improvement_actions", scope);
        validateOptionalStringArray(rec, "sources", scope);

        validateOptionalString(rec, "explanation", scope);
        validateOptionalString(rec, "explanation_en", scope);
        validateOptionalString(rec, "explanation_km", scope);
    }

    private void validateRiskAssessment(JsonNode rec, String scope) {
        if (!rec.has("risk_assessment") || !rec.get("risk_assessment").isObject()) {
            throw new BadGatewayException("AI service " + scope + " is missing required 'risk_assessment' object");
        }
        JsonNode riskAssessment = rec.get("risk_assessment");
        String riskScope = scope + ".risk_assessment";
        if (riskAssessment.isEmpty()) {
            throw new BadGatewayException("AI service " + riskScope + " must not be empty");
        }

        validateRiskSummary(riskAssessment, "business_risk_summary", riskScope,
                new String[]{"high_count", "moderate_count", "low_count"});
        validateRiskSummary(riskAssessment, "data_uncertainty_summary", riskScope,
                new String[]{"high_or_insufficient_count"});

        if (!riskAssessment.has("top_risks") || !riskAssessment.get("top_risks").isArray()) {
            throw new BadGatewayException("AI service " + riskScope + " is missing required 'top_risks' array");
        }
        JsonNode topRisks = riskAssessment.get("top_risks");
        for (int r = 0; r < topRisks.size(); r++) {
            String itemScope = riskScope + ".top_risks[" + r + "]";
            JsonNode riskItem = topRisks.get(r);
            if (riskItem == null || !riskItem.isObject() || riskItem.isEmpty()) {
                throw new BadGatewayException("AI service " + itemScope + " must be a non-empty JSON object");
            }
            requireNonBlankString(riskItem, "category", itemScope);
            String level = requireNonBlankString(riskItem, "level", itemScope);
            if (!VALID_ITEM_RISK_LEVELS.contains(level)) {
                throw new BadGatewayException(
                        "AI service " + itemScope + " has unsupported risk level '" + level + "'"
                );
            }
            if (riskItem.hasNonNull("risk_type")) {
                String riskType = requireNonBlankString(riskItem, "risk_type", itemScope);
                if (!VALID_RISK_TYPES.contains(riskType)) {
                    throw new BadGatewayException(
                            "AI service " + itemScope + " has unsupported risk_type '" + riskType + "'"
                    );
                }
            }
            for (String optTextField : new String[]{
                    "description",
                    "supporting_evidence",
                    "potential_impact",
                    "suggested_mitigation",
                    "missing_information",
                    "uncertainty_explanation"
            }) {
                validateOptionalNonBlankString(riskItem, optTextField, itemScope);
            }
        }
    }

    private void validateRiskSummary(
            JsonNode riskAssessment,
            String field,
            String parentScope,
            String[] optionalCountFields
    ) {
        if (!riskAssessment.has(field) || !riskAssessment.get(field).isObject()) {
            throw new BadGatewayException(
                    "AI service " + parentScope + " is missing required '" + field + "' object"
            );
        }
        JsonNode summary = riskAssessment.get(field);
        String summaryScope = parentScope + "." + field;
        if (summary.isEmpty()) {
            throw new BadGatewayException("AI service " + summaryScope + " must not be empty");
        }
        String overallLevel = requireNonBlankString(summary, "overall_level", summaryScope);
        if (!VALID_SUMMARY_RISK_LEVELS.contains(overallLevel)) {
            throw new BadGatewayException(
                    "AI service " + summaryScope + " has unsupported overall_level '" + overallLevel + "'"
            );
        }
        for (String countField : optionalCountFields) {
            if (summary.has(countField)) {
                BigInteger countVal = requireStrictIntegralNumber(summary, countField, summaryScope);
                if (countVal.signum() < 0) {
                    throw new BadGatewayException(
                            "AI service " + summaryScope + "." + countField + " must be non-negative"
                    );
                }
            }
        }
        validateOptionalNonBlankString(summary, "note", summaryScope);
    }

    private String requireNonBlankString(JsonNode node, String field, String scope) {
        if (!node.has(field)) {
            throw new BadGatewayException("AI service " + scope + " is missing required field '" + field + "'");
        }
        JsonNode val = node.get(field);
        if (val == null || !val.isString() || val.asString().isBlank()) {
            throw new BadGatewayException(
                    "AI service " + scope + " field '" + field + "' must be a non-blank string"
            );
        }
        return val.asString().trim();
    }

    private String validateOptionalString(JsonNode node, String field, String scope) {
        if (!node.hasNonNull(field)) {
            return null;
        }
        JsonNode val = node.get(field);
        if (!val.isString()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must be a string");
        }
        String trimmed = val.asString().trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private String validateOptionalNonBlankString(JsonNode node, String field, String scope) {
        if (!node.hasNonNull(field)) {
            return null;
        }
        JsonNode val = node.get(field);
        if (!val.isString() || val.asString().isBlank()) {
            throw new BadGatewayException(
                    "AI service " + scope + " field '" + field + "' must be a non-blank string when present"
            );
        }
        return val.asString().trim();
    }

    private void requireStrictFalseBoolean(JsonNode node, String field, String scope) {
        if (!node.has(field)) {
            throw new BadGatewayException(
                    "AI service " + scope + " is missing required scientific invariant field '" + field + "'"
            );
        }
        JsonNode val = node.get(field);
        if (val == null || !val.isBoolean()) {
            throw new BadGatewayException(
                    "AI service " + scope + " field '" + field + "' must be a JSON boolean"
            );
        }
        if (val.asBoolean()) {
            throw new BadGatewayException(
                    "AI service violated scientific invariant: " + scope + "." + field + " must be false"
            );
        }
    }

    private void requireStrictTrueBoolean(JsonNode node, String field, String scope) {
        if (!node.has(field)) {
            throw new BadGatewayException(
                    "AI service " + scope + " is missing required boolean field '" + field + "'"
            );
        }
        JsonNode val = node.get(field);
        if (val == null || !val.isBoolean() || !val.asBoolean()) {
            throw new BadGatewayException(
                    "AI service violated validation gate: " + scope + "." + field + " must be boolean true"
            );
        }
    }

    private BigInteger requireStrictIntegralNumber(JsonNode node, String field, String scope) {
        if (!node.has(field)) {
            throw new BadGatewayException("AI service " + scope + " is missing required integer field '" + field + "'");
        }
        JsonNode val = node.get(field);
        // Strictly reject floats (0.0, 0.9), strings ("0"), booleans, and nulls; use BigInteger to avoid overflow.
        if (val == null || !val.isIntegralNumber() || val.isFloatingPointNumber()) {
            throw new BadGatewayException(
                    "AI service " + scope + " field '" + field + "' must be a strict JSON integer"
            );
        }
        return val.bigIntegerValue();
    }

    private void requireExactNumber(JsonNode node, String field, double expected, String scope) {
        if (!node.has(field)) {
            throw new BadGatewayException("AI service " + scope + " is missing required numeric field '" + field + "'");
        }
        JsonNode val = node.get(field);
        if (val == null || !val.isNumber()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must be a JSON number");
        }
        double num = val.asDouble();
        if (!Double.isFinite(num) || Math.abs(num - expected) > COMPLIANCE_TOLERANCE) {
            throw new BadGatewayException(
                    "AI service " + scope + " field '" + field + "' must equal " + expected
            );
        }
    }

    private void rejectIfNonNull(JsonNode node, String field, String scope) {
        if (node.hasNonNull(field)) {
            throw new BadGatewayException(
                    "AI service violated scientific invariant: " + scope + "." + field + " must be null"
            );
        }
    }

    private void requireNumberInRange(JsonNode node, String field, double min, double max, String scope) {
        if (!node.has(field)) {
            throw new BadGatewayException("AI service " + scope + " is missing required numeric field '" + field + "'");
        }
        JsonNode val = node.get(field);
        if (val == null || !val.isNumber()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must be a JSON number");
        }
        double num = val.asDouble();
        if (!Double.isFinite(num) || num < min || num > max) {
            throw new BadGatewayException(
                    "AI service " + scope + " field '" + field + "' must be between " + min + " and " + max
            );
        }
    }

    private void validateOptionalNonNegativeNumber(JsonNode node, String field, String scope) {
        if (!node.hasNonNull(field)) {
            return;
        }
        JsonNode val = node.get(field);
        if (!val.isNumber()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must be a JSON number");
        }
        double num = val.asDouble();
        if (!Double.isFinite(num) || num < 0.0) {
            throw new BadGatewayException(
                    "AI service " + scope + " field '" + field + "' must be a finite non-negative number"
            );
        }
    }

    private void validateOptionalObject(JsonNode node, String field, String scope) {
        if (node.hasNonNull(field) && !node.get(field).isObject()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must be a JSON object");
        }
    }

    private void validateOptionalStringArray(JsonNode node, String field, String scope) {
        if (!node.hasNonNull(field)) {
            return;
        }
        JsonNode arr = node.get(field);
        if (!arr.isArray()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must be a JSON array");
        }
        for (int i = 0; i < arr.size(); i++) {
            JsonNode elem = arr.get(i);
            if (elem == null || !elem.isString()) {
                throw new BadGatewayException(
                        "AI service " + scope + " field '" + field + "[" + i + "]' must be a string"
                );
            }
        }
    }

    private void requireNonEmptyStringArray(JsonNode node, String field, String scope) {
        if (!node.has(field) || !node.get(field).isArray()) {
            throw new BadGatewayException("AI service " + scope + " is missing required '" + field + "' array");
        }
        JsonNode arr = node.get(field);
        if (arr.isEmpty()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must not be empty");
        }
        for (int i = 0; i < arr.size(); i++) {
            JsonNode elem = arr.get(i);
            if (elem == null || !elem.isString() || elem.asString().isBlank()) {
                throw new BadGatewayException(
                        "AI service " + scope + " field '" + field + "[" + i + "]' must be a non-blank string"
                );
            }
        }
    }

    private void validateOptionalNonBlankStringArray(JsonNode node, String field, String scope) {
        if (!node.hasNonNull(field)) {
            return;
        }
        JsonNode arr = node.get(field);
        if (!arr.isArray()) {
            throw new BadGatewayException("AI service " + scope + " field '" + field + "' must be a JSON array");
        }
        for (int i = 0; i < arr.size(); i++) {
            JsonNode elem = arr.get(i);
            if (elem == null || !elem.isString() || elem.asString().isBlank()) {
                throw new BadGatewayException(
                        "AI service " + scope + " field '" + field + "[" + i + "]' must be a non-blank string"
                );
            }
        }
    }
}
