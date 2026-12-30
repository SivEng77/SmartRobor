package com.smartrobor.backend.ai.service;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.dto.AiFinancialSimulationResponse;
import com.smartrobor.backend.ai.dto.AiRecommendationRequest;
import com.smartrobor.backend.ai.dto.AiRecommendationRunResponse;
import com.smartrobor.backend.ai.dto.AiRiskAssessmentResponse;
import com.smartrobor.backend.ai.dto.AiUserFeedbackResponse;
import com.smartrobor.backend.ai.dto.CompareBusinessesRequest;
import com.smartrobor.backend.ai.dto.CreateAiFeedbackRequest;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.ai.dto.FastApiUserProfileV75;
import com.smartrobor.backend.ai.dto.FinancialScenariosRequest;
import com.smartrobor.backend.ai.dto.FinancialWhatIfRequest;
import com.smartrobor.backend.ai.dto.RiskAssessRequest;
import com.smartrobor.backend.ai.dto.UserBusinessProfileRequest;
import com.smartrobor.backend.ai.dto.UserBusinessProfileResponse;
import com.smartrobor.backend.ai.model.AiFinancialSimulation;
import com.smartrobor.backend.ai.model.AiRecommendationRun;
import com.smartrobor.backend.ai.model.AiRiskAssessment;
import com.smartrobor.backend.ai.model.AiUserFeedback;
import com.smartrobor.backend.ai.model.UserBusinessProfile;
import com.smartrobor.backend.ai.repository.AiFinancialSimulationRepository;
import com.smartrobor.backend.ai.repository.AiRecommendationRunRepository;
import com.smartrobor.backend.ai.repository.AiRiskAssessmentRepository;
import com.smartrobor.backend.ai.repository.AiUserFeedbackRepository;
import com.smartrobor.backend.ai.repository.UserBusinessProfileRepository;
import com.smartrobor.backend.ai.validation.CambodiaJurisdictionRegistry;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.service.OwnedProjectLoader;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * Orchestrates user business profiles, V7.5 recommendations, business catalog comparison,
 * financial feasibility / break-even / what-if simulations, 12-category risk assessments,
 * and consumer application feedback with PostgreSQL persistence and strict user ownership.
 */
@Service
public class AiDecisionSupportService {

    private static final BigDecimal MAX_MONETARY = new BigDecimal("100000000000");
    private static final Set<Integer> ALLOWED_TOP_N = Set.of(1, 2, 3, 5, 10);
    private static final Set<String> ALLOWED_LANGS = Set.of("km", "en");
    private static final Set<String> ALLOWED_CURRENCIES = Set.of("USD", "KHR");
    private static final Set<String> ALLOWED_PREMISES = Set.of("own", "rent", "home", "mobile", "online");
    private static final Set<String> ALLOWED_WORK_COMMITMENT = Set.of("full_time", "part_time", "flexible");
    private static final Set<String> ALLOWED_RISK_TOLERANCE = Set.of("low", "moderate", "high");
    private static final Set<String> ALLOWED_MODES = Set.of("online", "physical", "home_based", "mobile");
    private static final Set<String> ALLOWED_WHAT_IF_TYPES = Set.of(
            "rent_increase_pct",
            "sales_decrease_pct",
            "hire_employee",
            "reduce_starting_capital",
            "own_equipment",
            "start_from_home",
            "change_location"
    );
    private static final Set<String> ALLOWED_FEEDBACK_TARGETS = Set.of(
            "RECOMMENDATION",
            "CHAT_MESSAGE",
            "FINANCIAL_SIMULATION",
            "RISK_ASSESSMENT",
            "BUSINESS_PLAN",
            "IDEA"
    );

    private final UserBusinessProfileRepository profileRepository;
    private final AiRecommendationRunRepository recommendationRunRepository;
    private final AiFinancialSimulationRepository financialSimulationRepository;
    private final AiRiskAssessmentRepository riskAssessmentRepository;
    private final AiUserFeedbackRepository feedbackRepository;
    private final BusinessProjectRepository projectRepository;
    private final FastApiAiClient aiClient;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate readTx;
    private final TransactionTemplate writeTx;

    public AiDecisionSupportService(
            UserBusinessProfileRepository profileRepository,
            AiRecommendationRunRepository recommendationRunRepository,
            AiFinancialSimulationRepository financialSimulationRepository,
            AiRiskAssessmentRepository riskAssessmentRepository,
            AiUserFeedbackRepository feedbackRepository,
            BusinessProjectRepository projectRepository,
            FastApiAiClient aiClient,
            ObjectMapper objectMapper,
            PlatformTransactionManager transactionManager
    ) {
        this.profileRepository = profileRepository;
        this.recommendationRunRepository = recommendationRunRepository;
        this.financialSimulationRepository = financialSimulationRepository;
        this.riskAssessmentRepository = riskAssessmentRepository;
        this.feedbackRepository = feedbackRepository;
        this.projectRepository = projectRepository;
        this.aiClient = aiClient;
        this.objectMapper = objectMapper;
        this.readTx = new TransactionTemplate(transactionManager);
        this.readTx.setReadOnly(true);
        this.writeTx = new TransactionTemplate(transactionManager);
    }

    // -------------------------------------------------------------------------
    // User Business Profile
    // -------------------------------------------------------------------------

    public UserBusinessProfileResponse getProfile(UUID userId) {
        UserBusinessProfile profile = readTx.execute(status -> profileRepository.findByUserId(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User business profile not found")));
        return UserBusinessProfileResponse.from(profile);
    }

    public UserBusinessProfileResponse upsertProfile(UUID userId, UserBusinessProfileRequest request) {
        if (request == null) {
            throw new BadRequestException("Profile payload is required");
        }
        String canonicalProvince = request.province() != null && !request.province().isBlank()
                ? CambodiaJurisdictionRegistry.validateAndResolveCanonical(request.province())
                : null;
        validateCoordinatePair(request.latitude(), request.longitude());
        validateBudgetAndReserve(request.investmentBudget(), request.emergencyReserve());
        String lang = normalizeEnum(request.preferredLanguage(), ALLOWED_LANGS, "preferredLanguage", "km");
        String currency = normalizeUpperEnum(request.currency(), ALLOWED_CURRENCIES, "currency", "USD");
        String premises = normalizeNullableEnum(request.premises(), ALLOWED_PREMISES, "premises");
        String commitment = normalizeNullableEnum(request.workCommitment(), ALLOWED_WORK_COMMITMENT, "workCommitment");
        String risk = normalizeNullableRisk(request.riskTolerance());
        List<String> modes = normalizeNullableAllowedList(request.businessModes(), ALLOWED_MODES, "businessModes");

        UserBusinessProfile saved = writeTx.execute(status -> {
            UserBusinessProfile entity = profileRepository.findByUserId(userId).orElseGet(() -> {
                UserBusinessProfile created = new UserBusinessProfile();
                created.setUserId(userId);
                return created;
            });
            entity.setProvince(canonicalProvince);
            entity.setLatitude(request.latitude());
            entity.setLongitude(request.longitude());
            entity.setPreferredLanguage(lang);
            entity.setInvestmentBudget(request.investmentBudget());
            entity.setEmergencyReserve(request.emergencyReserve());
            entity.setCurrency(currency);
            entity.setPremises(premises);
            entity.setWorkCommitment(commitment);
            entity.setAvailableHoursPerWeek(request.availableHoursPerWeek());
            entity.setRiskTolerance(risk);
            entity.setSkillsJson(toJsonOrNull(request.skills()));
            entity.setGoalsJson(toJsonOrNull(request.goals()));
            entity.setBusinessModesJson(toJsonOrNull(modes));
            entity.setPreferredCategoriesJson(toJsonOrNull(request.preferredCategories()));
            entity.setExcludedCategoriesJson(toJsonOrNull(request.excludedCategories()));
            entity.setExistingEquipmentJson(toJsonOrNull(request.existingEquipment()));
            return profileRepository.saveAndFlush(entity);
        });
        return UserBusinessProfileResponse.from(saved);
    }

    public JsonNode validateProfileWithAi(UserBusinessProfileRequest request) {
        FastApiUserProfileV75 fastApiProfile = toFastApiProfile(request);
        Map<String, Object> payload = Map.of("profile", fastApiProfile);
        return aiClient.validateProfileV75(payload);
    }

    // -------------------------------------------------------------------------
    // Business Recommendations & History
    // -------------------------------------------------------------------------

    public AiRecommendationRunResponse recommend(
            UUID userId,
            AiRecommendationRequest request,
            UUID headerRequestKey
    ) {
        if (request == null) {
            throw new BadRequestException("Recommendation request payload is required");
        }
        UUID effectiveRequestKey = request.requestKey() != null ? request.requestKey() : headerRequestKey;
        if (effectiveRequestKey != null) {
            Optional<AiRecommendationRun> existing = readTx.execute(status ->
                    recommendationRunRepository.findByUserIdAndRequestKey(userId, effectiveRequestKey));
            if (existing != null && existing.isPresent()) {
                return AiRecommendationRunResponse.from(existing.get());
            }
        }

        int topN = request.topN() != null ? request.topN() : 5;
        if (!ALLOWED_TOP_N.contains(topN)) {
            throw new BadRequestException("topN must be one of 1, 2, 3, 5, or 10");
        }
        validateBudgetAndReserve(request.investmentBudget(), request.emergencyReserve());
        validateCoordinatePair(request.latitude(), request.longitude());

        String canonicalProvince = request.province() != null && !request.province().isBlank()
                ? CambodiaJurisdictionRegistry.validateAndResolveCanonical(request.province())
                : null;
        String lang = normalizeEnum(request.preferredLanguage(), ALLOWED_LANGS, "preferredLanguage", "km");
        String currency = normalizeUpperEnum(request.currency(), ALLOWED_CURRENCIES, "currency", "USD");
        String premises = normalizeNullableEnum(request.premises(), ALLOWED_PREMISES, "premises");
        String commitment = normalizeNullableEnum(request.workCommitment(), ALLOWED_WORK_COMMITMENT, "workCommitment");
        String risk = normalizeNullableRisk(request.riskTolerance());
        List<String> modes = normalizeNullableAllowedList(request.businessModes(), ALLOWED_MODES, "businessModes");

        if (request.projectId() != null) {
            readTx.executeWithoutResult(status ->
                    OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId()));
        }

        FastApiUserProfileV75 profile = new FastApiUserProfileV75(
                canonicalProvince,
                request.latitude(),
                request.longitude(),
                lang,
                request.investmentBudget() != null ? request.investmentBudget().doubleValue() : null,
                request.emergencyReserve() != null ? request.emergencyReserve().doubleValue() : null,
                currency,
                premises,
                commitment,
                request.availableHoursPerWeek(),
                risk,
                cleanList(request.skills()),
                cleanList(request.goals()),
                modes,
                cleanList(request.preferredCategories()),
                cleanList(request.excludedCategories()),
                cleanList(request.existingEquipment())
        );
        FastApiRecommendRequest upstreamRequest = new FastApiRecommendRequest(
                profile,
                topN,
                Boolean.TRUE.equals(request.includeRagEvidence())
        );

        // Execute HTTP call outside database transaction.
        JsonNode aiResponse = aiClient.recommendV75(upstreamRequest);

        AiRecommendationRun saved = writeTx.execute(status -> {
            if (request.projectId() != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId());
            }
            AiRecommendationRun run = new AiRecommendationRun();
            run.setUserId(userId);
            run.setProjectId(request.projectId());
            run.setRequestKey(effectiveRequestKey);
            run.setProvince(canonicalProvince);
            run.setInvestmentBudget(request.investmentBudget());
            run.setEmergencyReserve(request.emergencyReserve());
            run.setCurrency(currency);
            run.setTopN(topN);
            run.setRecommendationStatus(aiResponse.path("recommendation_status").asString("UNKNOWN"));
            run.setReturnedCount(aiResponse.path("recommendations").size());
            run.setRequestPayloadJson(objectMapper.valueToTree(upstreamRequest));
            run.setResponsePayloadJson(aiResponse);
            run.setAiVersion(aiResponse.path("version").asString("7.5"));
            run.setAiEngine(aiResponse.path("engine").asString("smartrobor_v7_5"));
            run.setProfitabilityPredictionEnabled(Boolean.FALSE);
            run.setDisclaimer(aiResponse.path("disclaimer").asString("Simulated Cambodian business estimates."));
            return recommendationRunRepository.saveAndFlush(run);
        });
        return AiRecommendationRunResponse.from(saved);
    }

    public List<AiRecommendationRunResponse> listRecommendations(UUID userId, UUID projectId) {
        return readTx.execute(status -> {
            if (projectId != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, projectId);
                return recommendationRunRepository.findAllByUserIdAndProjectIdOrderByCreatedAtDesc(userId, projectId)
                        .stream().map(AiRecommendationRunResponse::from).toList();
            }
            return recommendationRunRepository.findAllByUserIdOrderByCreatedAtDesc(userId)
                    .stream().map(AiRecommendationRunResponse::from).toList();
        });
    }

    public AiRecommendationRunResponse getRecommendation(UUID userId, UUID runId) {
        AiRecommendationRun run = readTx.execute(status -> loadOwnedRecommendation(userId, runId));
        return AiRecommendationRunResponse.from(run);
    }

    public JsonNode listBusinesses(String category, String mode, String evidenceQuality, String query) {
        return aiClient.listBusinessesV75(category, mode, evidenceQuality, query);
    }

    public JsonNode compareBusinesses(CompareBusinessesRequest request) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("business_ids", cleanList(request.businessIds()));
        if (request.profile() != null) {
            payload.put("profile", toFastApiProfile(request.profile()));
        }
        return aiClient.compareBusinessesV75(payload);
    }

    // -------------------------------------------------------------------------
    // Financial Feasibility, Startup Cost, Break-Even & What-If
    // -------------------------------------------------------------------------

    public AiFinancialSimulationResponse computeFinancialScenarios(
            UUID userId,
            FinancialScenariosRequest request,
            UUID headerRequestKey
    ) {
        UUID effectiveRequestKey = request.requestKey() != null ? request.requestKey() : headerRequestKey;
        if (effectiveRequestKey != null) {
            Optional<AiFinancialSimulation> existing = readTx.execute(status ->
                    financialSimulationRepository.findByUserIdAndRequestKey(userId, effectiveRequestKey));
            if (existing != null && existing.isPresent()) {
                return AiFinancialSimulationResponse.from(existing.get());
            }
        }

        BigDecimal reserve = request.emergencyReserve() != null ? request.emergencyReserve() : BigDecimal.ZERO;
        validateBudgetAndReserve(request.investmentBudget(), reserve);
        String premises = normalizeEnum(request.premises(), ALLOWED_PREMISES, "premises", "rent");
        String currency = normalizeUpperEnum(request.currency(), ALLOWED_CURRENCIES, "currency", "USD");

        if (request.projectId() != null) {
            readTx.executeWithoutResult(status ->
                    OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId()));
        }

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("business_id", request.businessId().trim());
        payload.put("investment_budget", request.investmentBudget().doubleValue());
        payload.put("emergency_reserve", reserve.doubleValue());
        payload.put("premises", premises);
        payload.put("currency", currency);
        if (request.overrides() != null && !request.overrides().isEmpty()) {
            payload.put("overrides", request.overrides());
        }

        JsonNode aiResponse = aiClient.computeFinancialScenariosV75(payload);

        AiFinancialSimulation saved = persistSimulation(
                userId,
                request.projectId(),
                effectiveRequestKey,
                "SCENARIOS",
                request.businessId().trim(),
                null,
                request.investmentBudget(),
                reserve,
                currency,
                premises,
                payload,
                aiResponse
        );
        return AiFinancialSimulationResponse.from(saved);
    }

    public AiFinancialSimulationResponse runFinancialWhatIf(
            UUID userId,
            FinancialWhatIfRequest request,
            UUID headerRequestKey
    ) {
        UUID effectiveRequestKey = request.requestKey() != null ? request.requestKey() : headerRequestKey;
        if (effectiveRequestKey != null) {
            Optional<AiFinancialSimulation> existing = readTx.execute(status ->
                    financialSimulationRepository.findByUserIdAndRequestKey(userId, effectiveRequestKey));
            if (existing != null && existing.isPresent()) {
                return AiFinancialSimulationResponse.from(existing.get());
            }
        }

        String whatIfType = normalizeEnum(request.whatIfType(), ALLOWED_WHAT_IF_TYPES, "whatIfType", null);
        BigDecimal reserve = request.emergencyReserve() != null ? request.emergencyReserve() : BigDecimal.ZERO;
        validateBudgetAndReserve(request.investmentBudget(), reserve);
        String premises = normalizeEnum(request.premises(), ALLOWED_PREMISES, "premises", "rent");
        String currency = normalizeUpperEnum(request.currency(), ALLOWED_CURRENCIES, "currency", "USD");
        String lang = normalizeEnum(request.language(), ALLOWED_LANGS, "language", "km");
        String canonicalProvince = request.province() != null && !request.province().isBlank()
                ? CambodiaJurisdictionRegistry.validateAndResolveCanonical(request.province())
                : null;

        if (request.projectId() != null) {
            readTx.executeWithoutResult(status ->
                    OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId()));
        }

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("what_if_type", whatIfType);
        payload.put("business_id", request.businessId().trim());
        payload.put("investment_budget", request.investmentBudget().doubleValue());
        payload.put("emergency_reserve", reserve.doubleValue());
        payload.put("premises", premises);
        payload.put("currency", currency);
        payload.put("language", lang);
        if (canonicalProvince != null) {
            payload.put("province", canonicalProvince);
        }
        if (request.parameter() != null) {
            payload.put("parameter", request.parameter());
        }
        if (request.overrides() != null && !request.overrides().isEmpty()) {
            payload.put("overrides", request.overrides());
        }

        JsonNode aiResponse = aiClient.runFinancialWhatIfV75(payload);

        AiFinancialSimulation saved = persistSimulation(
                userId,
                request.projectId(),
                effectiveRequestKey,
                "WHAT_IF",
                request.businessId().trim(),
                whatIfType,
                request.investmentBudget(),
                reserve,
                currency,
                premises,
                payload,
                aiResponse
        );
        return AiFinancialSimulationResponse.from(saved);
    }

    public List<AiFinancialSimulationResponse> listFinancialSimulations(UUID userId, UUID projectId) {
        return readTx.execute(status -> {
            if (projectId != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, projectId);
                return financialSimulationRepository.findAllByUserIdAndProjectIdOrderByCreatedAtDesc(userId, projectId)
                        .stream().map(AiFinancialSimulationResponse::from).toList();
            }
            return financialSimulationRepository.findAllByUserIdOrderByCreatedAtDesc(userId)
                    .stream().map(AiFinancialSimulationResponse::from).toList();
        });
    }

    public AiFinancialSimulationResponse getFinancialSimulation(UUID userId, UUID simulationId) {
        AiFinancialSimulation sim = readTx.execute(status -> loadOwnedSimulation(userId, simulationId));
        return AiFinancialSimulationResponse.from(sim);
    }

    // -------------------------------------------------------------------------
    // Risk Assessments
    // -------------------------------------------------------------------------

    public AiRiskAssessmentResponse assessRisk(UUID userId, RiskAssessRequest request) {
        if (request.projectId() != null) {
            readTx.executeWithoutResult(status ->
                    OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId()));
        }

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("business_id", request.businessId().trim());
        String canonicalProvince = null;
        if (request.profile() != null) {
            FastApiUserProfileV75 profile = toFastApiProfile(request.profile());
            canonicalProvince = profile.province();
            payload.put("profile", profile);
        }

        JsonNode aiResponse = aiClient.assessRiskV75(payload);
        String finalProvince = canonicalProvince;

        AiRiskAssessment saved = writeTx.execute(status -> {
            if (request.projectId() != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId());
            }
            AiRiskAssessment entity = new AiRiskAssessment();
            entity.setUserId(userId);
            entity.setProjectId(request.projectId());
            entity.setBusinessId(request.businessId().trim());
            entity.setProvince(finalProvince);
            entity.setBusinessRiskLevel(extractRiskLevel(aiResponse.path("business_risk_summary").path("overall_level")));
            entity.setDataUncertaintyLevel(extractRiskLevel(aiResponse.path("data_uncertainty_summary").path("overall_level")));
            entity.setRequestPayloadJson(objectMapper.valueToTree(payload));
            entity.setResponsePayloadJson(aiResponse);
            entity.setAiVersion(aiResponse.path("version").asString("7.5"));
            entity.setAiEngine(aiResponse.path("engine").asString("smartrobor_v7_5"));
            entity.setProfitabilityPredictionEnabled(Boolean.FALSE);
            return riskAssessmentRepository.saveAndFlush(entity);
        });
        return AiRiskAssessmentResponse.from(saved);
    }

    public List<AiRiskAssessmentResponse> listRiskAssessments(UUID userId, UUID projectId) {
        return readTx.execute(status -> {
            if (projectId != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, projectId);
                return riskAssessmentRepository.findAllByUserIdAndProjectIdOrderByCreatedAtDesc(userId, projectId)
                        .stream().map(AiRiskAssessmentResponse::from).toList();
            }
            return riskAssessmentRepository.findAllByUserIdOrderByCreatedAtDesc(userId)
                    .stream().map(AiRiskAssessmentResponse::from).toList();
        });
    }

    public AiRiskAssessmentResponse getRiskAssessment(UUID userId, UUID assessmentId) {
        AiRiskAssessment entity = readTx.execute(status -> loadOwnedRiskAssessment(userId, assessmentId));
        return AiRiskAssessmentResponse.from(entity);
    }

    // -------------------------------------------------------------------------
    // Consumer Application Feedback (Strictly Separate from V7.7 Human Eval)
    // -------------------------------------------------------------------------

    public AiUserFeedbackResponse submitFeedback(UUID userId, CreateAiFeedbackRequest request) {
        String targetType = normalizeUpperEnum(request.targetType(), ALLOWED_FEEDBACK_TARGETS, "targetType", null);
        boolean hasComment = request.comment() != null && !request.comment().isBlank();
        if (request.rating() == null && request.helpful() == null && !hasComment) {
            throw new BadRequestException("Provide at least one of rating, helpful, or comment");
        }

        AiUserFeedback saved = writeTx.execute(status -> {
            AiUserFeedback entity = new AiUserFeedback();
            entity.setUserId(userId);
            entity.setTargetType(targetType);
            entity.setTargetId(request.targetId());
            entity.setRating(request.rating());
            entity.setHelpful(request.helpful());
            entity.setComment(hasComment ? request.comment().trim() : null);
            entity.setAiVersion(request.aiVersion() != null && !request.aiVersion().isBlank()
                    ? request.aiVersion().trim()
                    : "7.7.2");
            entity.setFeedbackScope("APP_USER_FEEDBACK");
            return feedbackRepository.saveAndFlush(entity);
        });
        return AiUserFeedbackResponse.from(saved);
    }

    public List<AiUserFeedbackResponse> listFeedback(UUID userId) {
        return readTx.execute(status -> feedbackRepository.findAllByUserIdOrderByCreatedAtDesc(userId)
                .stream().map(AiUserFeedbackResponse::from).toList());
    }

    // -------------------------------------------------------------------------
    // Internal Helpers
    // -------------------------------------------------------------------------

    private AiFinancialSimulation persistSimulation(
            UUID userId,
            UUID projectId,
            UUID requestKey,
            String simulationType,
            String businessId,
            String whatIfType,
            BigDecimal budget,
            BigDecimal reserve,
            String currency,
            String premises,
            Map<String, Object> requestPayload,
            JsonNode aiResponse
    ) {
        JsonNode metricsRoot = "WHAT_IF".equals(simulationType) && aiResponse.has("after")
                ? aiResponse.path("after")
                : aiResponse;
        BigDecimal startupCost = extractMoney(metricsRoot, "capital_summary", "total_startup_cost");
        BigDecimal fixedMonthly = extractMoney(metricsRoot, "base_metrics", "monthly_fixed_cost");
        BigDecimal breakEvenRev = extractMoney(metricsRoot, "base_metrics", "break_even_revenue");
        BigDecimal breakEvenUnits = extractMoney(metricsRoot, "base_metrics", "break_even_units_per_month");
        BigDecimal fundingGap = extractMoney(metricsRoot, "capital_summary", "funding_gap");
        String disclaimer = firstText(
                aiResponse.path("disclaimer"),
                metricsRoot.path("disclaimer"),
                "Simulated Cambodian financial estimates only; verify local supplier prices and rent before investing."
        );

        return writeTx.execute(status -> {
            if (projectId != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, projectId);
            }
            AiFinancialSimulation entity = new AiFinancialSimulation();
            entity.setUserId(userId);
            entity.setProjectId(projectId);
            entity.setRequestKey(requestKey);
            entity.setSimulationType(simulationType);
            entity.setBusinessId(businessId);
            entity.setWhatIfType(whatIfType);
            entity.setInvestmentBudget(budget);
            entity.setEmergencyReserve(reserve);
            entity.setCurrency(currency);
            entity.setPremises(premises);
            entity.setSimulatedEstimate(Boolean.TRUE);
            entity.setStartupCostBase(startupCost);
            entity.setMonthlyFixedCostBase(fixedMonthly);
            entity.setBreakEvenRevenue(breakEvenRev);
            entity.setBreakEvenUnits(breakEvenUnits);
            entity.setFundingGapBase(fundingGap);
            entity.setRequestPayloadJson(objectMapper.valueToTree(requestPayload));
            entity.setResponsePayloadJson(aiResponse);
            entity.setAiVersion(firstText(aiResponse.path("version"), metricsRoot.path("version"), "7.5"));
            entity.setAiEngine(firstText(aiResponse.path("engine"), metricsRoot.path("engine"), "smartrobor_v7_5_financial"));
            entity.setDisclaimer(disclaimer);
            return financialSimulationRepository.saveAndFlush(entity);
        });
    }

    public FastApiUserProfileV75 toFastApiProfile(UserBusinessProfileRequest request) {
        if (request == null) {
            throw new BadRequestException("Profile payload is required");
        }
        validateCoordinatePair(request.latitude(), request.longitude());
        validateBudgetAndReserve(request.investmentBudget(), request.emergencyReserve());
        String canonicalProvince = request.province() != null && !request.province().isBlank()
                ? CambodiaJurisdictionRegistry.validateAndResolveCanonical(request.province())
                : null;
        String lang = normalizeEnum(request.preferredLanguage(), ALLOWED_LANGS, "preferredLanguage", "km");
        String currency = normalizeUpperEnum(request.currency(), ALLOWED_CURRENCIES, "currency", "USD");
        String premises = normalizeNullableEnum(request.premises(), ALLOWED_PREMISES, "premises");
        String commitment = normalizeNullableEnum(request.workCommitment(), ALLOWED_WORK_COMMITMENT, "workCommitment");
        String risk = normalizeNullableRisk(request.riskTolerance());
        List<String> modes = normalizeNullableAllowedList(request.businessModes(), ALLOWED_MODES, "businessModes");

        return new FastApiUserProfileV75(
                canonicalProvince,
                request.latitude(),
                request.longitude(),
                lang,
                request.investmentBudget() != null ? request.investmentBudget().doubleValue() : null,
                request.emergencyReserve() != null ? request.emergencyReserve().doubleValue() : null,
                currency,
                premises,
                commitment,
                request.availableHoursPerWeek(),
                risk,
                cleanList(request.skills()),
                cleanList(request.goals()),
                modes,
                cleanList(request.preferredCategories()),
                cleanList(request.excludedCategories()),
                cleanList(request.existingEquipment())
        );
    }

    private AiRecommendationRun loadOwnedRecommendation(UUID userId, UUID runId) {
        AiRecommendationRun run = recommendationRunRepository.findById(runId)
                .orElseThrow(() -> new ResourceNotFoundException("AI recommendation run not found"));
        if (!run.getUserId().equals(userId)) {
            throw new ForbiddenException("You do not have access to this AI recommendation run");
        }
        return run;
    }

    private AiFinancialSimulation loadOwnedSimulation(UUID userId, UUID simulationId) {
        AiFinancialSimulation sim = financialSimulationRepository.findById(simulationId)
                .orElseThrow(() -> new ResourceNotFoundException("AI financial simulation not found"));
        if (!sim.getUserId().equals(userId)) {
            throw new ForbiddenException("You do not have access to this AI financial simulation");
        }
        return sim;
    }

    private AiRiskAssessment loadOwnedRiskAssessment(UUID userId, UUID assessmentId) {
        AiRiskAssessment assessment = riskAssessmentRepository.findById(assessmentId)
                .orElseThrow(() -> new ResourceNotFoundException("AI risk assessment not found"));
        if (!assessment.getUserId().equals(userId)) {
            throw new ForbiddenException("You do not have access to this AI risk assessment");
        }
        return assessment;
    }

    private void validateBudgetAndReserve(BigDecimal budget, BigDecimal reserve) {
        if (budget != null) {
            if (budget.compareTo(BigDecimal.ZERO) < 0) {
                throw new BadRequestException("investmentBudget must be non-negative");
            }
            if (budget.compareTo(MAX_MONETARY) > 0) {
                throw new BadRequestException("investmentBudget exceeds maximum allowed amount");
            }
        }
        if (reserve != null) {
            if (reserve.compareTo(BigDecimal.ZERO) < 0) {
                throw new BadRequestException("emergencyReserve must be non-negative");
            }
            if (reserve.compareTo(MAX_MONETARY) > 0) {
                throw new BadRequestException("emergencyReserve exceeds maximum allowed amount");
            }
        }
        if (budget != null && reserve != null && reserve.compareTo(budget) > 0) {
            throw new BadRequestException("emergencyReserve cannot exceed investmentBudget");
        }
    }

    private void validateCoordinatePair(Double latitude, Double longitude) {
        if ((latitude == null) != (longitude == null)) {
            throw new BadRequestException("Provide both latitude and longitude together, or omit both");
        }
        if (latitude != null && (!Double.isFinite(latitude) || !Double.isFinite(longitude))) {
            throw new BadRequestException("Coordinates must be finite numbers");
        }
    }

    private String normalizeEnum(String raw, Set<String> allowed, String fieldName, String defaultValue) {
        if (raw == null || raw.isBlank()) {
            if (defaultValue != null) {
                return defaultValue;
            }
            throw new BadRequestException(fieldName + " is required");
        }
        String normalized = raw.trim().toLowerCase(Locale.ROOT);
        if (!allowed.contains(normalized)) {
            throw new BadRequestException(fieldName + " must be one of " + allowed);
        }
        return normalized;
    }

    private String normalizeUpperEnum(String raw, Set<String> allowed, String fieldName, String defaultValue) {
        if (raw == null || raw.isBlank()) {
            if (defaultValue != null) {
                return defaultValue;
            }
            throw new BadRequestException(fieldName + " is required");
        }
        String normalized = raw.trim().toUpperCase(Locale.ROOT);
        if (!allowed.contains(normalized)) {
            throw new BadRequestException(fieldName + " must be one of " + allowed);
        }
        return normalized;
    }

    private String normalizeNullableEnum(String raw, Set<String> allowed, String fieldName) {
        if (raw == null || raw.isBlank()) {
            return null;
        }
        return normalizeEnum(raw, allowed, fieldName, null);
    }

    private String normalizeNullableRisk(String raw) {
        if (raw == null || raw.isBlank()) {
            return null;
        }
        String mapped = "medium".equalsIgnoreCase(raw.trim()) ? "moderate" : raw;
        return normalizeEnum(mapped, ALLOWED_RISK_TOLERANCE, "riskTolerance", null);
    }

    private List<String> normalizeNullableAllowedList(List<String> raw, Set<String> allowed, String fieldName) {
        if (raw == null || raw.isEmpty()) {
            return null;
        }
        return raw.stream()
                .map(item -> normalizeEnum(item, allowed, fieldName, null))
                .distinct()
                .toList();
    }

    private List<String> cleanList(List<String> raw) {
        if (raw == null || raw.isEmpty()) {
            return null;
        }
        List<String> cleaned = raw.stream()
                .filter(s -> s != null && !s.isBlank())
                .map(String::trim)
                .distinct()
                .toList();
        return cleaned.isEmpty() ? null : cleaned;
    }

    private JsonNode toJsonOrNull(List<String> values) {
        List<String> cleaned = cleanList(values);
        return cleaned == null ? null : objectMapper.valueToTree(cleaned);
    }

    private String extractRiskLevel(JsonNode node) {
        String level = node != null && node.isString() ? node.asString().trim().toUpperCase(Locale.ROOT) : "MODERATE";
        return Set.of("LOW", "MODERATE", "HIGH", "INSUFFICIENT_EVIDENCE").contains(level)
                ? level
                : "INSUFFICIENT_EVIDENCE";
    }

    private BigDecimal extractMoney(JsonNode root, String section, String field) {
        if (root == null || root.isMissingNode()) {
            return null;
        }
        JsonNode val = root.path(section).path(field);
        if (val.isNumber()) {
            return BigDecimal.valueOf(val.asDouble()).setScale(2, RoundingMode.HALF_UP);
        }
        if (val.isObject() && val.has("amount") && val.get("amount").isNumber()) {
            return BigDecimal.valueOf(val.get("amount").asDouble()).setScale(2, RoundingMode.HALF_UP);
        }
        if (val.isString()) {
            try {
                return new BigDecimal(val.asString().trim()).setScale(2, RoundingMode.HALF_UP);
            } catch (NumberFormatException ignored) {
                return null;
            }
        }
        return null;
    }

    private String firstText(JsonNode a, JsonNode b, String fallback) {
        if (a != null && a.isString() && !a.asString().isBlank()) {
            return a.asString().trim();
        }
        if (b != null && b.isString() && !b.asString().isBlank()) {
            return b.asString().trim();
        }
        return fallback;
    }
}
