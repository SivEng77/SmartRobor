package com.smartrobor.backend.support;

import java.util.List;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.node.ArrayNode;
import tools.jackson.databind.node.ObjectNode;

/**
 * Shared builders producing realistic FastAPI V7.5 payloads matching
 * machine_learning/src/v7_5/engine.py and machine_learning/src/v7_5/risk_compare_plan.py.
 */
public final class FastApiV75TestFixtures {

    public static final String DEFAULT_DISCLAIMER =
            "Recommendations use deterministic multi-factor scoring over simulated/illustrative assumptions "
                    + "and public Cambodian records (OSM, MoC, Economic Census 2022). "
                    + "Suitability scores are NOT probabilities of business success or profit.";

    public static final String DEFAULT_SUITABILITY_DISCLAIMER =
            "Explainable 15-factor fit score (0-100). NEVER a probability of business success or profitability.";

    private FastApiV75TestFixtures() {
    }

    public static ObjectNode recommendResponse(
            ObjectMapper mapper,
            String status,
            int requestedCount,
            List<ObjectNode> recommendations
    ) {
        ObjectNode root = mapper.createObjectNode();
        root.put("version", "7.5.1");
        root.put("engine", "7.5");
        root.put("recommendation_status", status);
        root.put("profitability_prediction_enabled", false);
        root.put("requested_count", requestedCount);
        root.put("returned_count", recommendations.size());
        root.put("disclaimer", DEFAULT_DISCLAIMER);

        boolean hasRecs = !recommendations.isEmpty();
        root.set("stage_10_validation", validStage10(mapper, hasRecs));

        ArrayNode recArray = mapper.createArrayNode();
        for (ObjectNode rec : recommendations) {
            recArray.add(rec);
        }
        root.set("recommendations", recArray);

        if ("PARTIAL_RECOMMENDATIONS".equals(status)) {
            root.put("guidance_en", "Returned " + recommendations.size() + " eligible option(s) out of " + requestedCount + ".");
            root.put("guidance_km", "រកឃើញអាជីវកម្មសមស្របចំនួន " + recommendations.size() + " ក្នុងចំណោម " + requestedCount + "។");
            root.set("empty_result_guidance", emptyGuidanceObject(mapper, status, false));
        } else if ("RECOMMENDATIONS_AVAILABLE".equals(status)) {
            root.set("empty_result_guidance", emptyGuidanceObject(mapper, status, false));
        } else {
            ObjectNode guidance = emptyGuidanceObject(mapper, status, true);
            if (guidance.hasNonNull("reason_en")) {
                root.put("guidance_en", guidance.get("reason_en").asString());
            } else {
                root.putNull("guidance_en");
            }
            if (guidance.hasNonNull("reason_km")) {
                root.put("guidance_km", guidance.get("reason_km").asString());
            } else {
                root.putNull("guidance_km");
            }
            root.set("empty_result_guidance", guidance);
        }
        return root;
    }

    public static ObjectNode validStage10(ObjectMapper mapper, boolean hasRecommendations) {
        ObjectNode stage10 = mapper.createObjectNode();
        stage10.put("passed", true);
        if (hasRecommendations) {
            stage10.put("duplicate_rate", 0.0);
            stage10.put("budget_constraint_compliance", 1.0);
        } else {
            stage10.putNull("duplicate_rate");
            stage10.putNull("budget_constraint_compliance");
        }
        stage10.put("hard_constraint_compliance", 1.0);
        stage10.put("claim_level_evidence_verified", true);
        stage10.put("unsupported_probability_claims", 0);
        return stage10;
    }

    public static ObjectNode emptyGuidanceObject(ObjectMapper mapper, String status, boolean emptyWorkflow) {
        ObjectNode guidance = mapper.createObjectNode();
        guidance.put("status", status);
        if ("NO_AFFORDABLE_BUSINESS".equals(status)) {
            guidance.put("reason_en", "No documented business covers startup and working capital within the current available budget.");
            guidance.put("reason_km", "គ្មានអាជីវកម្មណាគ្របដណ្តប់ទាំងទុនចាប់ផ្តើម និងទុនបង្វិលក្នុងដើមទុនបច្ចុប្បន្នទេ។");
            guidance.put("available_capital_usd", 0.0);
            guidance.put("emergency_reserve_protected_usd", 200.0);
            guidance.put("min_additional_capital_usd", 150.0);
            ArrayNode enActions = mapper.createArrayNode();
            enActions.add("List existing equipment you already own to reduce startup capital.");
            enActions.add("Validate demand with 10 local customers before committing funds.");
            guidance.set("suggested_next_actions_en", enActions);
            ArrayNode kmActions = mapper.createArrayNode();
            kmActions.add("បញ្ចូលឧបករណ៍ដែលអ្នកមានស្រាប់ដើម្បីកាត់បន្ថយចំណាយដំបូង។");
            kmActions.add("សម្ភាសអតិថិជនគោលដៅ ១០ នាក់មុនពេលចំណាយទុន។");
            guidance.set("suggested_next_actions_km", kmActions);
        } else if ("CLARIFICATION_REQUIRED".equals(status)) {
            guidance.put("reason_en", "Please confirm your investment budget and currency (USD or KHR).");
            guidance.put("reason_km", "សូមបញ្ជាក់ដើមទុន និងរូបិយប័ណ្ណ (USD ឬ KHR) ដើម្បីផ្ទៀងផ្ទាត់។");
            guidance.putNull("available_capital_usd");
            guidance.putNull("emergency_reserve_protected_usd");
            guidance.putNull("min_additional_capital_usd");
            ArrayNode enActions = mapper.createArrayNode();
            enActions.add("Confirm investment budget and currency (USD or KHR).");
            guidance.set("suggested_next_actions_en", enActions);
            ArrayNode kmActions = mapper.createArrayNode();
            kmActions.add("បញ្ជាក់ដើមទុនសរុប និងរូបិយប័ណ្ណ (USD ឬ KHR)។");
            guidance.set("suggested_next_actions_km", kmActions);
        } else if ("CONSTRAINT_CONFLICT".equals(status)) {
            guidance.put("reason_en", "No business qualifies because your active constraints conflict.");
            guidance.put("reason_km", "គ្មានអាជីវកម្មណាអាចជាប់លក្ខខណ្ឌបានទេ ដោយសារលក្ខខណ្ឌមានការប៉ះទង្គិចគ្នា។");
            guidance.put("available_capital_usd", 1000.0);
            guidance.put("emergency_reserve_protected_usd", 0.0);
            guidance.putNull("min_additional_capital_usd");
            ArrayNode enActions = mapper.createArrayNode();
            enActions.add("Update weekly available hours (>0 hrs/wk) or remove contradictory exclusions.");
            guidance.set("suggested_next_actions_en", enActions);
            ArrayNode kmActions = mapper.createArrayNode();
            kmActions.add("កែសម្រួលម៉ោងធ្វើការប្រចាំសប្តាហ៍ ឬដកចេញលក្ខខណ្ឌដែលផ្ទុយគ្នា។");
            guidance.set("suggested_next_actions_km", kmActions);
        } else if ("INSUFFICIENT_EVIDENCE".equals(status)) {
            // Mirrors machine_learning/src/v7_5/engine.py where INSUFFICIENT_EVIDENCE leaves
            // reason_en/reason_km null and suggested_next_actions_* empty while supplying clarification questions.
            guidance.putNull("reason_en");
            guidance.putNull("reason_km");
            guidance.put("available_capital_usd", 1000.0);
            guidance.put("emergency_reserve_protected_usd", 0.0);
            guidance.putNull("min_additional_capital_usd");
            guidance.set("suggested_next_actions_en", mapper.createArrayNode());
            guidance.set("suggested_next_actions_km", mapper.createArrayNode());
        } else {
            guidance.putNull("reason_en");
            guidance.putNull("reason_km");
            guidance.set("suggested_next_actions_en", mapper.createArrayNode());
            guidance.set("suggested_next_actions_km", mapper.createArrayNode());
        }
        guidance.put("clarification_question_en",
                "Do you already own a laptop, smartphone, motorbike, or specific skills that could reduce startup costs?");
        guidance.put("clarification_question_km",
                "តើអ្នកមានកុំព្យូទ័រ ទូរស័ព្ទ ម៉ូតូ ឬជំនាញអ្វីខ្លះ ដែលអាចប្រើសម្រាប់ចាប់ផ្តើមអាជីវកម្មបាន?");
        if (emptyWorkflow) {
            ObjectNode guarantees = mapper.createObjectNode();
            guarantees.put("emergency_reserve_reduced", false);
            guarantees.put("budget_inflated", false);
            guarantees.put("conditional_promoted_to_eligible", false);
            guarantees.put("borrowing_recommended_automatically", false);
            guidance.set("safety_guarantees", guarantees);
        }
        return guidance;
    }

    public static ObjectNode coffeeRecommendation(ObjectMapper mapper) {
        return recommendation(
                mapper,
                "mobile_coffee_cart",
                "cafe",
                "Mobile Coffee Cart",
                "រទេះលក់កាហ្វេចល័ត",
                "Food and beverage",
                "Street / mobile coffee kiosk",
                84.5,
                1450.0,
                "រទេះលក់កាហ្វេចល័ត សមស្របនឹងទុន $2,500",
                "Collect 3 local quotes for equipment"
        );
    }

    public static ObjectNode clothingRecommendation(ObjectMapper mapper) {
        return recommendation(
                mapper,
                "online_clothing_shop",
                "clothes",
                "Online Clothing Shop",
                "ហាងលក់សម្លៀកបំពាក់អនឡាញ",
                "Retail",
                "Social commerce apparel",
                80.0,
                850.0,
                "Home-based online apparel shop",
                "Verify courier rates"
        );
    }

    public static ObjectNode laundryRecommendation(ObjectMapper mapper) {
        return recommendation(
                mapper,
                "laundry_service",
                "laundry",
                "Laundry Service",
                "សេវាកម្មបោកអ៊ុតសម្លៀកបំពាក់",
                "Service",
                "Wash-dry-fold neighborhood laundry",
                76.8,
                2100.0,
                "Neighborhood wash-dry-fold service",
                "Compare commercial washer quotes"
        );
    }

    public static ObjectNode recommendation(
            ObjectMapper mapper,
            String businessId,
            String taxonomyId,
            String nameEn,
            String nameKm,
            String category,
            String subcategory,
            double suitabilityScore,
            double requiredCapitalUsd,
            String explanation,
            String improvementAction
    ) {
        ObjectNode rec = mapper.createObjectNode();
        rec.put("business_id", businessId);
        rec.put("taxonomy_id", taxonomyId);
        rec.put("business_name", nameEn);
        rec.put("business_name_km", nameKm);
        rec.put("category", category);
        rec.put("subcategory", subcategory);
        rec.put("eligibility_status", "ELIGIBLE");
        rec.put("suitability_score", suitabilityScore);
        rec.put("suitability_is_probability", false);
        rec.put("suitability_disclaimer", DEFAULT_SUITABILITY_DISCLAIMER);
        rec.putNull("predicted_profitability");
        rec.put("profitability_prediction_enabled", false);
        rec.put("evidence_coverage_pct", 64.0);
        rec.put("financial_feasibility_status", "AFFORDABLE");

        ObjectNode fin = mapper.createObjectNode();
        fin.put("total_required_capital_usd", requiredCapitalUsd);
        rec.set("financial_feasibility", fin);

        rec.set("risk_assessment", validRiskAssessment(mapper));

        ArrayNode neg = mapper.createArrayNode();
        neg.add("High nearby competition");
        rec.set("negative_factors", neg);

        rec.put("explanation", explanation);

        ArrayNode actions = mapper.createArrayNode();
        actions.add(improvementAction);
        rec.set("improvement_actions", actions);
        return rec;
    }

    public static ObjectNode validRiskAssessment(ObjectMapper mapper) {
        ObjectNode risk = mapper.createObjectNode();
        ObjectNode bizSummary = mapper.createObjectNode();
        bizSummary.put("overall_level", "MODERATE");
        bizSummary.put("high_count", 1);
        bizSummary.put("moderate_count", 4);
        bizSummary.put("low_count", 2);
        bizSummary.put("note", "Reflects operational, financial, and market risks.");
        risk.set("business_risk_summary", bizSummary);

        ObjectNode uncSummary = mapper.createObjectNode();
        uncSummary.put("overall_level", "MODERATE");
        uncSummary.put("high_or_insufficient_count", 1);
        uncSummary.put("note", "Reflects missing user inputs and public-data limitations.");
        risk.set("data_uncertainty_summary", uncSummary);

        ArrayNode topRisks = mapper.createArrayNode();
        ObjectNode topRisk = mapper.createObjectNode();
        topRisk.put("category", "competition_risk");
        topRisk.put("level", "HIGH");
        topRisk.put("risk_type", "BUSINESS_RISK");
        topRisk.put("description", "Dense nearby competitors require clear differentiation.");
        topRisk.put("suggested_mitigation", "Visit 5 nearby competitors to audit pricing and quality.");
        topRisks.add(topRisk);
        risk.set("top_risks", topRisks);
        return risk;
    }
}
