package com.smartrobor.backend.planning.idea.service;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.ai.dto.FastApiUserProfileV75;
import com.smartrobor.backend.ai.validation.CambodiaJurisdictionRegistry;
import com.smartrobor.backend.ai.validation.FastApiV75ResponseValidator;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.idea.dto.BusinessIdeaResponse;
import com.smartrobor.backend.planning.idea.dto.GenerateBusinessIdeasRequest;
import com.smartrobor.backend.planning.idea.dto.GenerateBusinessIdeasResponse;
import com.smartrobor.backend.planning.idea.model.AiBusinessIdea;
import com.smartrobor.backend.planning.idea.repository.AiBusinessIdeaRepository;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository.ProvincialBenchmarkRow;
import com.smartrobor.backend.planning.idea.service.LocalBenchmarkRelevanceEvaluator.IdeaBenchmarkEvaluation;
import com.smartrobor.backend.planning.idea.service.LocalBenchmarkRelevanceEvaluator.TopLevelDisclosure;
import com.smartrobor.backend.planning.project.model.BusinessProject;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.repository.ProjectCoordinatesProjection;
import com.smartrobor.backend.planning.project.service.OwnedProjectLoader;
import java.math.BigDecimal;
import java.time.Clock;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.node.ArrayNode;
import tools.jackson.databind.node.ObjectNode;

/**
 * Bridges PostgreSQL (business_projects, users, market_benchmarks, ai_business_ideas) with the
 * stateless FastAPI AI microservice (POST /api/v7_5/recommend).
 *
 * Three-phase transaction architecture:
 *   Phase 1 (short read-only DB tx): load owned project, validate FastAPI input boundaries, capture snapshot.
 *   Phase 2 (no active DB tx): call FastAPI HTTP endpoint and enforce V7.5 contract + scientific invariants.
 *   Phase 3 (short write DB tx): acquire owner-scoped row lock, verify snapshot consistency (409 on drift),
 *                                load current provincial benchmarks, evaluate per-idea relevance, and persist.
 */
@Service
public class AiIdeaGenerationService {

    private static final int DEFAULT_TOP_N = 3;
    private static final Set<Integer> ALLOWED_TOP_N = Set.of(1, 2, 3, 5, 10);
    private static final Set<String> ALLOWED_PREMISES = Set.of("own", "rent", "home", "mobile", "online");
    private static final Set<String> ALLOWED_WORK_COMMITMENT = Set.of("full_time", "part_time", "flexible");
    private static final Set<String> ALLOWED_RISK_TOLERANCE = Set.of("low", "moderate", "high");
    private static final Set<String> ALLOWED_BUSINESS_MODES = Set.of("online", "physical", "home_based", "mobile");
    private static final Set<String> ALLOWED_CURRENCIES = Set.of("USD", "KHR");

    // Matches FastAPI UserProfileV75 numeric and list-length boundaries (profiling.py).
    static final BigDecimal MAX_AI_MONETARY_AMOUNT = new BigDecimal("100000000000");
    private static final int MAX_SKILLS_ITEMS = 40;
    private static final int MAX_GOALS_ITEMS = 15;
    private static final int MAX_BUSINESS_MODES = 4;
    private static final int MAX_PREFERRED_CATEGORIES = 20;
    private static final int MAX_EXCLUDED_CATEGORIES = 30;
    private static final int MAX_EXISTING_EQUIPMENT = 30;

    // FastAPI UserProfileV75 enforces Cambodia geographic bounds (9.5..15.0 lat, 102.0..108.0 lon).
    private static final double CAMBODIA_MIN_LAT = 9.5;
    private static final double CAMBODIA_MAX_LAT = 15.0;
    private static final double CAMBODIA_MIN_LON = 102.0;
    private static final double CAMBODIA_MAX_LON = 108.0;

    // Tolerance (~1 cm) avoids false snapshot drift from IEEE-754 PostGIS round-trip formatting.
    private static final double COORDINATE_EPSILON = 1e-7;

    private static final String STALE_PROJECT_CONFLICT_MESSAGE =
            "Project inputs changed during AI generation. Please generate recommendations again.";

    private final BusinessProjectRepository projectRepository;
    private final AiBusinessIdeaRepository ideaRepository;
    private final UserRepository userRepository;
    private final LocalBenchmarkSnapshotRepository benchmarkSnapshotRepository;
    private final FastApiAiClient aiClient;
    private final FastApiV75ResponseValidator responseValidator;
    private final AiServiceProperties aiServiceProperties;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate readTx;
    private final TransactionTemplate writeTx;
    private final Clock clock;

    @Autowired
    public AiIdeaGenerationService(
            BusinessProjectRepository projectRepository,
            AiBusinessIdeaRepository ideaRepository,
            UserRepository userRepository,
            LocalBenchmarkSnapshotRepository benchmarkSnapshotRepository,
            FastApiAiClient aiClient,
            FastApiV75ResponseValidator responseValidator,
            AiServiceProperties aiServiceProperties,
            ObjectMapper objectMapper,
            PlatformTransactionManager transactionManager
    ) {
        this(
                projectRepository,
                ideaRepository,
                userRepository,
                benchmarkSnapshotRepository,
                aiClient,
                responseValidator,
                aiServiceProperties,
                objectMapper,
                transactionManager,
                Clock.systemUTC()
        );
    }

    AiIdeaGenerationService(
            BusinessProjectRepository projectRepository,
            AiBusinessIdeaRepository ideaRepository,
            UserRepository userRepository,
            LocalBenchmarkSnapshotRepository benchmarkSnapshotRepository,
            FastApiAiClient aiClient,
            FastApiV75ResponseValidator responseValidator,
            AiServiceProperties aiServiceProperties,
            ObjectMapper objectMapper,
            PlatformTransactionManager transactionManager,
            Clock clock
    ) {
        this.projectRepository = projectRepository;
        this.ideaRepository = ideaRepository;
        this.userRepository = userRepository;
        this.benchmarkSnapshotRepository = benchmarkSnapshotRepository;
        this.aiClient = aiClient;
        this.responseValidator = responseValidator;
        this.aiServiceProperties = aiServiceProperties;
        this.objectMapper = objectMapper;
        this.readTx = new TransactionTemplate(transactionManager);
        this.readTx.setReadOnly(true);
        this.writeTx = new TransactionTemplate(transactionManager);
        this.clock = clock;
    }

    public GenerateBusinessIdeasResponse generateAndSaveIdeas(
            UUID entrepreneurId,
            UUID projectId,
            GenerateBusinessIdeasRequest rawRequest
    ) {
        GenerateBusinessIdeasRequest request = rawRequest != null ? rawRequest : GenerateBusinessIdeasRequest.defaults();
        ValidatedOptions options = validateOptions(request);

        // Phase 1 (short read-only DB tx): verify ownership, validate FastAPI boundaries, and capture input snapshot.
        ProjectInputSnapshot snapshot = readTx.execute(status -> loadAndValidateProjectSnapshot(
                entrepreneurId, projectId, options
        ));
        if (snapshot == null) {
            throw new ResourceNotFoundException("Business project not found");
        }

        // Phase 2 (strictly outside any DB transaction so HikariCP connections and row locks are never held during HTTP I/O).
        FastApiRecommendRequest fastApiRequest = buildFastApiRequest(snapshot, options);
        JsonNode aiResponse = aiClient.recommendV75(fastApiRequest);

        // Enforce full FastAPI V7.5 schema contract and scientific invariants atomically before any DB write.
        responseValidator.validateRecommendResponse(aiResponse, options.topN());

        // Phase 3 (short write DB tx): lock caller-owned project row, re-verify input snapshot consistency,
        // evaluate fresh provincial benchmarks per recommendation, and persist atomically.
        PersistenceOutcome outcome = writeTx.execute(status -> verifySnapshotEvaluateAndPersist(
                snapshot,
                aiResponse
        ));
        if (outcome == null) {
            throw new ResourceNotFoundException("Business project not found");
        }

        JsonNode emptyGuidance = aiResponse.hasNonNull("empty_result_guidance")
                ? aiResponse.get("empty_result_guidance")
                : null;
        TopLevelDisclosure topDisclosure = outcome.topLevelDisclosure();

        return new GenerateBusinessIdeasResponse(
                textOrNull(aiResponse, "recommendation_status"),
                textOrNull(aiResponse, "version"),
                textOrNull(aiResponse, "engine"),
                aiResponse.get("profitability_prediction_enabled").asBoolean(),
                textOrNull(aiResponse, "disclaimer"),
                textOrNull(aiResponse, "guidance_en"),
                textOrNull(aiResponse, "guidance_km"),
                topDisclosure.status(),
                topDisclosure.message(),
                topDisclosure.assumptionLabel(),
                topDisclosure.verificationGuidance(),
                topDisclosure.localBenchmarksCount(),
                outcome.persistedIdeas(),
                emptyGuidance
        );
    }

    private ProjectInputSnapshot loadAndValidateProjectSnapshot(
            UUID entrepreneurId,
            UUID projectId,
            ValidatedOptions options
    ) {
        BusinessProject project = OwnedProjectLoader.loadOwnedProject(projectRepository, entrepreneurId, projectId);

        // Validate generation-specific FastAPI UserProfileV75 boundaries locally before any outbound AI call
        // without restricting general project CRUD storage constraints.
        String rawProvince = trimToNull(project.getProvince());
        String canonicalProvince = CambodiaJurisdictionRegistry.validateAndResolveCanonical(rawProvince);

        BigDecimal budget = project.getBudgetAmount();
        if (budget == null) {
            throw new BadRequestException("Project budgetAmount must be set before generating AI business ideas");
        }
        if (budget.compareTo(BigDecimal.ZERO) < 0) {
            throw new BadRequestException("Project budgetAmount must be non-negative");
        }
        if (budget.compareTo(MAX_AI_MONETARY_AMOUNT) > 0) {
            throw new BadRequestException(
                    "Project budgetAmount exceeds AI service maximum of " + MAX_AI_MONETARY_AMOUNT.toPlainString()
            );
        }
        if (options.emergencyReserve() != null && options.emergencyReserve().compareTo(budget) > 0) {
            throw new BadRequestException("Emergency reserve cannot exceed project budgetAmount");
        }

        String currency = resolveValidatedCurrency(project.getCurrency());
        String rawSkills = trimToNull(project.getSkills());
        String rawGoals = trimToNull(project.getGoals());
        List<String> skills = parseBoundedFreeTextList(rawSkills, MAX_SKILLS_ITEMS, "Project skills");
        List<String> goals = parseBoundedFreeTextList(rawGoals, MAX_GOALS_ITEMS, "Project goals");

        ProjectCoordinatesProjection coords = projectRepository.findCoordinatesByProjectId(projectId).orElse(null);
        Double latitude = coords != null ? coords.getLatitude() : null;
        Double longitude = coords != null ? coords.getLongitude() : null;
        validateCoordinatePair(latitude, longitude);

        String language = resolveLanguagePreference(entrepreneurId);

        return new ProjectInputSnapshot(
                project.getId(),
                project.getEntrepreneurId(),
                rawProvince,
                canonicalProvince,
                budget,
                currency,
                rawSkills,
                rawGoals,
                latitude,
                longitude,
                language,
                skills,
                goals
        );
    }

    private PersistenceOutcome verifySnapshotEvaluateAndPersist(
            ProjectInputSnapshot originalSnapshot,
            JsonNode aiResponse
    ) {
        // Acquire owner-scoped PostgreSQL FOR UPDATE lock BEFORE reading current mutable state
        // so concurrent project edits or deletes serialize cleanly and non-owners fail fast with 403.
        BusinessProject currentProject = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository,
                originalSnapshot.entrepreneurId(),
                originalSnapshot.projectId()
        );

        // Reload all material generation inputs inside the locked write transaction and reject stale writes.
        ProjectCoordinatesProjection currentCoords = projectRepository
                .findCoordinatesByProjectId(originalSnapshot.projectId())
                .orElse(null);
        Double currentLat = currentCoords != null ? currentCoords.getLatitude() : null;
        Double currentLon = currentCoords != null ? currentCoords.getLongitude() : null;
        String currentLanguage = resolveLanguagePreference(originalSnapshot.entrepreneurId());

        if (hasMaterialInputChanged(originalSnapshot, currentProject, currentLat, currentLon, currentLanguage)) {
            throw new ConflictException(STALE_PROJECT_CONFLICT_MESSAGE);
        }

        // Query current market_benchmarks inside Phase 3 so benchmark citations and missing-price disclosures
        // always reflect the latest committed PostgreSQL benchmark state at persistence time.
        List<ProvincialBenchmarkRow> provincialBenchmarks = benchmarkSnapshotRepository.findByProvinceWithCategory(
                originalSnapshot.rawProvince(),
                originalSnapshot.canonicalProvince()
        );

        JsonNode recommendations = aiResponse.get("recommendations");
        if (recommendations.isEmpty()) {
            TopLevelDisclosure emptyDisclosure = LocalBenchmarkRelevanceEvaluator.aggregateTopLevel(
                    originalSnapshot.canonicalProvince(),
                    List.of()
            );
            return new PersistenceOutcome(List.of(), emptyDisclosure);
        }

        LocalDate evaluationDate = LocalDate.now(clock);
        int maxAgeDays = aiServiceProperties.getBenchmarkMaxAgeDays();

        List<AiBusinessIdea> entitiesToSave = new ArrayList<>(recommendations.size());
        List<IdeaBenchmarkEvaluation> perIdeaEvaluations = new ArrayList<>(recommendations.size());

        for (JsonNode rec : recommendations) {
            IdeaBenchmarkEvaluation ideaEval = LocalBenchmarkRelevanceEvaluator.evaluateForRecommendation(
                    originalSnapshot.canonicalProvince(),
                    rec,
                    provincialBenchmarks,
                    evaluationDate,
                    maxAgeDays
            );
            perIdeaEvaluations.add(ideaEval);
            entitiesToSave.add(mapRecommendationToEntity(
                    originalSnapshot.projectId(),
                    originalSnapshot.language(),
                    aiResponse,
                    rec,
                    ideaEval
            ));
        }

        List<AiBusinessIdea> saved = ideaRepository.saveAllAndFlush(entitiesToSave);
        UUID selectedIdeaId = currentProject.getSelectedIdeaId();
        List<BusinessIdeaResponse> persistedResponses = saved.stream()
                .map(idea -> BusinessIdeaResponse.from(idea, selectedIdeaId))
                .toList();

        TopLevelDisclosure topDisclosure = LocalBenchmarkRelevanceEvaluator.aggregateTopLevel(
                originalSnapshot.canonicalProvince(),
                perIdeaEvaluations
        );
        return new PersistenceOutcome(persistedResponses, topDisclosure);
    }

    private boolean hasMaterialInputChanged(
            ProjectInputSnapshot snapshot,
            BusinessProject currentProject,
            Double currentLat,
            Double currentLon,
            String currentLanguage
    ) {
        if (!Objects.equals(snapshot.projectId(), currentProject.getId())
                || !Objects.equals(snapshot.entrepreneurId(), currentProject.getEntrepreneurId())) {
            return true;
        }
        if (!Objects.equals(snapshot.rawProvince(), trimToNull(currentProject.getProvince()))) {
            return true;
        }
        if (!sameNumericAmount(snapshot.budgetAmount(), currentProject.getBudgetAmount())) {
            return true;
        }
        String currentCurrency = trimToNull(currentProject.getCurrency());
        if (!Objects.equals(snapshot.currency(), currentCurrency != null ? currentCurrency.toUpperCase(Locale.ROOT) : "USD")) {
            return true;
        }
        if (!Objects.equals(snapshot.rawSkills(), trimToNull(currentProject.getSkills()))) {
            return true;
        }
        if (!Objects.equals(snapshot.rawGoals(), trimToNull(currentProject.getGoals()))) {
            return true;
        }
        if (!sameCoordinate(snapshot.latitude(), currentLat) || !sameCoordinate(snapshot.longitude(), currentLon)) {
            return true;
        }
        return !Objects.equals(snapshot.language(), currentLanguage);
    }

    private boolean sameNumericAmount(BigDecimal a, BigDecimal b) {
        if (a == null || b == null) {
            return a == null && b == null;
        }
        // Numeric comparison treats equivalent scales such as 1000.0 and 1000.00 as identical.
        return a.compareTo(b) == 0;
    }

    private boolean sameCoordinate(Double a, Double b) {
        if (a == null || b == null) {
            return a == null && b == null;
        }
        return Double.isFinite(a) && Double.isFinite(b) && Math.abs(a - b) <= COORDINATE_EPSILON;
    }

    private FastApiRecommendRequest buildFastApiRequest(ProjectInputSnapshot snapshot, ValidatedOptions options) {
        // Omit coordinates outside Cambodia bounds so valid global coordinates stored by project CRUD
        // do not fail FastAPI UserProfileV75 Cambodia geographic range checks (9.5..15.0, 102.0..108.0).
        Double lat = null;
        Double lon = null;
        if (snapshot.latitude() != null && snapshot.longitude() != null
                && snapshot.latitude() >= CAMBODIA_MIN_LAT && snapshot.latitude() <= CAMBODIA_MAX_LAT
                && snapshot.longitude() >= CAMBODIA_MIN_LON && snapshot.longitude() <= CAMBODIA_MAX_LON) {
            lat = snapshot.latitude();
            lon = snapshot.longitude();
        }

        FastApiUserProfileV75 profile = new FastApiUserProfileV75(
                snapshot.rawProvince(),
                lat,
                lon,
                snapshot.language(),
                snapshot.budgetAmount().doubleValue(),
                options.emergencyReserve() != null ? options.emergencyReserve().doubleValue() : null,
                snapshot.currency(),
                options.premises(),
                options.workCommitment(),
                options.availableHoursPerWeek(),
                options.riskTolerance(),
                snapshot.skills().isEmpty() ? null : snapshot.skills(),
                snapshot.goals().isEmpty() ? null : snapshot.goals(),
                options.businessModes(),
                options.preferredCategories(),
                options.excludedCategories(),
                options.existingEquipment()
        );

        return new FastApiRecommendRequest(profile, options.topN(), options.includeRagEvidence());
    }

    private AiBusinessIdea mapRecommendationToEntity(
            UUID projectId,
            String language,
            JsonNode aiResponse,
            JsonNode rec,
            IdeaBenchmarkEvaluation ideaEval
    ) {
        String title = resolveTitle(rec, language);
        String summary = resolveSummary(rec, language, title);

        String globalDisclaimer = textOrNull(aiResponse, "disclaimer");
        String suitabilityDisclaimer = textOrNull(rec, "suitability_disclaimer");
        // Preserve upstream validated boolean invariants directly (never fabricate safe defaults).
        boolean suitabilityIsProbability = rec.get("suitability_is_probability").asBoolean();
        boolean profitabilityEnabled = rec.get("profitability_prediction_enabled").asBoolean();

        ObjectNode assumptions = objectMapper.createObjectNode();
        copyIfPresent(rec, assumptions, "business_id", "businessId");
        copyIfPresent(rec, assumptions, "taxonomy_id", "taxonomyId");
        copyIfPresent(rec, assumptions, "business_name", "businessNameEn");
        copyIfPresent(rec, assumptions, "business_name_km", "businessNameKm");
        copyIfPresent(rec, assumptions, "category", "category");
        copyIfPresent(rec, assumptions, "subcategory", "subcategory");
        copyIfPresent(rec, assumptions, "business_model", "businessModel");
        copyIfPresent(rec, assumptions, "operating_configuration", "operatingConfiguration");
        copyIfPresent(rec, assumptions, "eligibility_status", "eligibilityStatus");
        copyIfPresent(rec, assumptions, "suitability_score", "suitabilityScore");
        assumptions.put("suitabilityIsProbability", suitabilityIsProbability);
        assumptions.put("profitabilityPredictionEnabled", profitabilityEnabled);
        if (suitabilityDisclaimer != null) {
            assumptions.put("suitabilityDisclaimer", suitabilityDisclaimer);
        }
        // FR-04 & Section 9: disclose per-idea local benchmark coverage explicitly without fabricating
        // sources or mislabeling regulatory fees / unrelated / historical rows as verified market prices.
        assumptions.put("localMarketDataStatus", ideaEval.status());
        assumptions.put("localMarketDataMessage", ideaEval.message());
        assumptions.put("assumptionLabel", ideaEval.assumptionLabel());
        assumptions.set("verificationGuidance", objectMapper.valueToTree(ideaEval.verificationGuidance()));
        copyIfPresent(rec, assumptions, "evidence_coverage_pct", "evidenceCoveragePct");
        copyIfPresent(rec, assumptions, "financial_feasibility_status", "financialFeasibilityStatus");
        copyIfPresent(rec, assumptions, "financial_feasibility", "financialFeasibility");
        copyIfPresent(rec, assumptions, "market_and_location", "marketAndLocation");
        copyIfPresent(rec, assumptions, "sources", "sources");
        if (globalDisclaimer != null) {
            assumptions.put("disclaimer", globalDisclaimer);
        }
        assumptions.set("localDbBenchmarks", objectMapper.valueToTree(ideaEval.verifiedMarketPrices()));
        if (!ideaEval.regulatoryFeeReferences().isEmpty()) {
            assumptions.set("regulatoryFeeBenchmarks", objectMapper.valueToTree(ideaEval.regulatoryFeeReferences()));
        }
        if (!ideaEval.historicalReferences().isEmpty()) {
            assumptions.set("historicalBenchmarkReferences", objectMapper.valueToTree(ideaEval.historicalReferences()));
        }
        if (!ideaEval.unverifiedFutureDateReferences().isEmpty()) {
            assumptions.set(
                    "unverifiedDateBenchmarkReferences",
                    objectMapper.valueToTree(ideaEval.unverifiedFutureDateReferences())
            );
        }
        if (!ideaEval.broadSectorContextBenchmarks().isEmpty()) {
            assumptions.set(
                    "broadSectorContextBenchmarks",
                    objectMapper.valueToTree(ideaEval.broadSectorContextBenchmarks())
            );
        }

        ObjectNode risks = objectMapper.createObjectNode();
        JsonNode riskAssessment = rec.path("risk_assessment");
        if (riskAssessment.isObject()) {
            copyIfPresent(riskAssessment, risks, "business_risk_summary", "businessRiskSummary");
            copyIfPresent(riskAssessment, risks, "data_uncertainty_summary", "dataUncertaintySummary");
            copyIfPresent(riskAssessment, risks, "top_risks", "topRisks");
        }
        copyIfPresent(rec, risks, "negative_factors", "negativeFactors");
        copyIfPresent(rec, risks, "missing_information", "missingInformation");

        ArrayNode checklist = objectMapper.createArrayNode();
        JsonNode actions = rec.path("improvement_actions");
        if (actions.isArray()) {
            for (JsonNode action : actions) {
                if (action.isString() && !action.asString().isBlank()) {
                    checklist.add(action.asString().trim());
                }
            }
        }
        if (ideaEval.verifiedMarketPrices().isEmpty()) {
            for (String step : ideaEval.verificationGuidance()) {
                checklist.add(step);
            }
        }

        AiBusinessIdea idea = new AiBusinessIdea();
        idea.setProjectId(projectId);
        idea.setTitle(truncate(title, 200));
        idea.setSummary(truncate(summary, 10_000));
        idea.setAssumptionsJson(assumptions);
        idea.setRisksJson(risks);
        idea.setValidationChecklistJson(checklist);
        return idea;
    }

    private ValidatedOptions validateOptions(GenerateBusinessIdeasRequest request) {
        int topN = request.topN() != null ? request.topN() : DEFAULT_TOP_N;
        if (!ALLOWED_TOP_N.contains(topN)) {
            throw new BadRequestException("topN must be one of 1, 2, 3, 5, or 10");
        }
        if (request.emergencyReserve() != null) {
            if (request.emergencyReserve().compareTo(BigDecimal.ZERO) < 0) {
                throw new BadRequestException("Emergency reserve must be non-negative");
            }
            if (request.emergencyReserve().compareTo(MAX_AI_MONETARY_AMOUNT) > 0) {
                throw new BadRequestException(
                        "Emergency reserve exceeds AI service maximum of " + MAX_AI_MONETARY_AMOUNT.toPlainString()
                );
            }
        }

        String premises = normalizeAllowedEnum(request.premises(), ALLOWED_PREMISES, "premises");
        String workCommitment = normalizeAllowedEnum(request.workCommitment(), ALLOWED_WORK_COMMITMENT, "workCommitment");
        String rawRisk = request.riskTolerance() != null && "medium".equalsIgnoreCase(request.riskTolerance().trim())
                ? "moderate"
                : request.riskTolerance();
        String riskTolerance = normalizeAllowedEnum(rawRisk, ALLOWED_RISK_TOLERANCE, "riskTolerance");

        Double hours = request.availableHoursPerWeek();
        if (hours != null && (!Double.isFinite(hours) || hours < 0.0 || hours > 112.0)) {
            throw new BadRequestException("availableHoursPerWeek must be between 0 and 112");
        }

        List<String> modes = normalizeAllowedList(
                request.businessModes(), ALLOWED_BUSINESS_MODES, "businessModes", MAX_BUSINESS_MODES
        );
        List<String> preferred = validateBoundedStringList(
                request.preferredCategories(), "preferredCategories", MAX_PREFERRED_CATEGORIES
        );
        List<String> excluded = validateBoundedStringList(
                request.excludedCategories(), "excludedCategories", MAX_EXCLUDED_CATEGORIES
        );
        List<String> equipment = validateBoundedStringList(
                request.existingEquipment(), "existingEquipment", MAX_EXISTING_EQUIPMENT
        );
        boolean includeRag = Boolean.TRUE.equals(request.includeRagEvidence());

        return new ValidatedOptions(
                topN,
                request.emergencyReserve(),
                premises,
                workCommitment,
                hours,
                riskTolerance,
                modes,
                preferred,
                excluded,
                equipment,
                includeRag
        );
    }

    private String resolveLanguagePreference(UUID entrepreneurId) {
        return userRepository.findById(entrepreneurId)
                .map(User::getLanguagePreference)
                .filter(lang -> "en".equalsIgnoreCase(lang) || "km".equalsIgnoreCase(lang))
                .map(lang -> lang.toLowerCase(Locale.ROOT))
                .orElse("km");
    }

    private String resolveValidatedCurrency(String rawCurrency) {
        if (rawCurrency == null || rawCurrency.isBlank()) {
            return "USD";
        }
        String upper = rawCurrency.trim().toUpperCase(Locale.ROOT);
        if (!ALLOWED_CURRENCIES.contains(upper)) {
            throw new BadRequestException("Unsupported currency for AI generation: " + upper);
        }
        return upper;
    }

    private void validateCoordinatePair(Double latitude, Double longitude) {
        if ((latitude == null) != (longitude == null)) {
            throw new BadRequestException("Both latitude and longitude must be provided together");
        }
        if (latitude != null && (!Double.isFinite(latitude) || !Double.isFinite(longitude))) {
            throw new BadRequestException("Project coordinates must be finite numeric values");
        }
    }

    private String resolveTitle(JsonNode rec, String language) {
        String km = textOrNull(rec, "business_name_km");
        String en = textOrNull(rec, "business_name");
        if ("km".equals(language) && km != null) {
            return km;
        }
        if (en != null) {
            return en;
        }
        if (km != null) {
            return km;
        }
        // Never fabricate placeholder titles when upstream identity is missing.
        throw new BadGatewayException("AI recommendation is missing required business name");
    }

    private String resolveSummary(JsonNode rec, String language, String fallbackTitle) {
        String primary = textOrNull(rec, "explanation");
        if (primary != null) {
            return primary;
        }
        String byLang = "km".equals(language) ? textOrNull(rec, "explanation_km") : textOrNull(rec, "explanation_en");
        if (byLang != null) {
            return byLang;
        }
        String other = textOrNull(rec, "explanation_en");
        if (other != null) {
            return other;
        }
        String kmOther = textOrNull(rec, "explanation_km");
        return kmOther != null ? kmOther : "AI-suggested business concept: " + fallbackTitle;
    }

    private void copyIfPresent(JsonNode source, ObjectNode target, String sourceKey, String targetKey) {
        if (source.hasNonNull(sourceKey)) {
            target.set(targetKey, source.get(sourceKey));
        }
    }

    private String textOrNull(JsonNode node, String field) {
        if (node == null || !node.hasNonNull(field)) {
            return null;
        }
        String value = node.path(field).asString("").trim();
        return value.isEmpty() ? null : value;
    }

    private List<String> parseBoundedFreeTextList(String raw, int maxItems, String fieldLabel) {
        if (raw == null || raw.isBlank()) {
            return List.of();
        }
        List<String> parsed = Arrays.stream(raw.split("[,;\\n|、]+"))
                .map(String::trim)
                .filter(item -> !item.isEmpty())
                .distinct()
                .toList();
        if (parsed.size() > maxItems) {
            throw new BadRequestException(
                    fieldLabel + " must not exceed AI service maximum of " + maxItems + " items"
            );
        }
        return parsed;
    }

    private String normalizeAllowedEnum(String raw, Set<String> allowed, String fieldName) {
        if (raw == null || raw.isBlank()) {
            return null;
        }
        String normalized = raw.trim().toLowerCase(Locale.ROOT);
        if (!allowed.contains(normalized)) {
            throw new BadRequestException(fieldName + " must be one of " + allowed);
        }
        return normalized;
    }

    private List<String> normalizeAllowedList(List<String> raw, Set<String> allowed, String fieldName, int maxItems) {
        if (raw == null || raw.isEmpty()) {
            return null;
        }
        if (raw.size() > maxItems) {
            throw new BadRequestException(fieldName + " must not exceed " + maxItems + " items");
        }
        List<String> normalized = new ArrayList<>();
        for (String item : raw) {
            if (item == null || item.isBlank()) {
                throw new BadRequestException(fieldName + " entries must not be null or blank");
            }
            String valid = normalizeAllowedEnum(item, allowed, fieldName);
            if (!normalized.contains(valid)) {
                normalized.add(valid);
            }
        }
        return normalized.isEmpty() ? null : List.copyOf(normalized);
    }

    private List<String> validateBoundedStringList(List<String> raw, String fieldName, int maxItems) {
        if (raw == null || raw.isEmpty()) {
            return null;
        }
        if (raw.size() > maxItems) {
            throw new BadRequestException(fieldName + " must not exceed " + maxItems + " items");
        }
        List<String> cleaned = new ArrayList<>(raw.size());
        for (String item : raw) {
            if (item == null || item.isBlank()) {
                throw new BadRequestException(fieldName + " entries must not be null or blank");
            }
            String trimmed = item.trim();
            if (!cleaned.contains(trimmed)) {
                cleaned.add(trimmed);
            }
        }
        return cleaned.isEmpty() ? null : List.copyOf(cleaned);
    }

    private String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private String truncate(String value, int maxLen) {
        return value.length() <= maxLen ? value : value.substring(0, maxLen);
    }

    private record ValidatedOptions(
            int topN,
            BigDecimal emergencyReserve,
            String premises,
            String workCommitment,
            Double availableHoursPerWeek,
            String riskTolerance,
            List<String> businessModes,
            List<String> preferredCategories,
            List<String> excludedCategories,
            List<String> existingEquipment,
            boolean includeRagEvidence
    ) {
    }

    private record ProjectInputSnapshot(
            UUID projectId,
            UUID entrepreneurId,
            String rawProvince,
            String canonicalProvince,
            BigDecimal budgetAmount,
            String currency,
            String rawSkills,
            String rawGoals,
            Double latitude,
            Double longitude,
            String language,
            List<String> skills,
            List<String> goals
    ) {
    }

    private record PersistenceOutcome(
            List<BusinessIdeaResponse> persistedIdeas,
            TopLevelDisclosure topLevelDisclosure
    ) {
    }
}
