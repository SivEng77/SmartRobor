package com.smartrobor.backend.ai.service;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.dto.ActionPlanRequest;
import com.smartrobor.backend.ai.dto.AiBusinessPlanResponse;
import com.smartrobor.backend.ai.dto.BinaryExportPayload;
import com.smartrobor.backend.ai.dto.GenerateBusinessPlanRequest;
import com.smartrobor.backend.ai.model.AiBusinessPlan;
import com.smartrobor.backend.ai.repository.AiBusinessPlanRepository;
import com.smartrobor.backend.ai.validation.CambodiaJurisdictionRegistry;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.service.OwnedProjectLoader;
import java.math.BigDecimal;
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
 * Orchestrates FastAPI V7 17-section business plan generation, SWOT, Business Model Canvas,
 * 30-day action plans, and multi-format document exports (JSON, DOCX, XLSX, PDF, Canvas/SWOT PNG)
 * with PostgreSQL persistence and strict per-user ownership isolation.
 */
@Service
public class AiBusinessPlanService {

    private static final BigDecimal MAX_MONETARY = new BigDecimal("100000000000");
    private static final Set<String> ALLOWED_LANGS = Set.of("km", "en");
    private static final Set<String> ALLOWED_CURRENCIES = Set.of("USD", "KHR");
    private static final Set<String> ALLOWED_V7_PREMISES = Set.of("own", "rent", "home", "online");
    private static final Set<String> ALLOWED_BUSINESS_TYPES = Set.of("PHYSICAL", "ONLINE", "HYBRID");

    private final AiBusinessPlanRepository planRepository;
    private final BusinessProjectRepository projectRepository;
    private final FastApiAiClient aiClient;
    private final AiDecisionSupportService decisionSupportService;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate readTx;
    private final TransactionTemplate writeTx;

    public AiBusinessPlanService(
            AiBusinessPlanRepository planRepository,
            BusinessProjectRepository projectRepository,
            FastApiAiClient aiClient,
            AiDecisionSupportService decisionSupportService,
            ObjectMapper objectMapper,
            PlatformTransactionManager transactionManager
    ) {
        this.planRepository = planRepository;
        this.projectRepository = projectRepository;
        this.aiClient = aiClient;
        this.decisionSupportService = decisionSupportService;
        this.objectMapper = objectMapper;
        this.readTx = new TransactionTemplate(transactionManager);
        this.readTx.setReadOnly(true);
        this.writeTx = new TransactionTemplate(transactionManager);
    }

    public AiBusinessPlanResponse generatePlan(
            UUID userId,
            GenerateBusinessPlanRequest request,
            UUID headerRequestKey
    ) {
        if (request == null) {
            throw new BadRequestException("Business plan request payload is required");
        }
        UUID effectiveRequestKey = request.requestKey() != null ? request.requestKey() : headerRequestKey;
        if (effectiveRequestKey != null) {
            Optional<AiBusinessPlan> existing = readTx.execute(status ->
                    planRepository.findByUserIdAndRequestKey(userId, effectiveRequestKey));
            if (existing != null && existing.isPresent()) {
                return AiBusinessPlanResponse.from(existing.get());
            }
        }

        String canonicalProvince = CambodiaJurisdictionRegistry.validateAndResolveCanonical(request.province());
        validateBudgetAndReserve(request.investmentBudget(), request.emergencyReserve());
        if ((request.latitude() == null) != (request.longitude() == null)) {
            throw new BadRequestException("Provide both latitude and longitude together, or omit both");
        }

        String lang = normalizeLang(request.language(), "en");
        String currency = normalizeCurrency(request.currency());
        String premises = normalizeV7Premises(request.availablePremises());
        String businessType = normalizeBusinessType(request.businessType());
        String category = (request.businessCategory() != null && !request.businessCategory().isBlank())
                ? request.businessCategory().trim()
                : "custom";
        String projectName = (request.projectName() != null && !request.projectName().isBlank())
                ? request.projectName().trim()
                : request.businessName().trim();

        if (request.projectId() != null) {
            readTx.executeWithoutResult(status ->
                    OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId()));
        }

        // Phase 2: Mint isolated V7 session token, create FastAPI V7 project, and generate full 17-section plan.
        JsonNode sessionRes = aiClient.mintV7Session();
        String v7Token = sessionRes.path("token").asString("").trim();
        if (v7Token.isEmpty()) {
            throw new BadGatewayException("AI planning service failed to mint a valid session token");
        }

        Map<String, Object> createPayload = new LinkedHashMap<>();
        createPayload.put("project_name", projectName);
        createPayload.put("business_name", request.businessName().trim());
        createPayload.put("business_category", category);
        createPayload.put("province", canonicalProvince);
        if (request.district() != null && !request.district().isBlank()) {
            createPayload.put("district", request.district().trim());
        }
        if (request.latitude() != null) {
            createPayload.put("latitude", request.latitude());
            createPayload.put("longitude", request.longitude());
        }
        if (request.investmentBudget() != null) {
            createPayload.put("investment_budget", request.investmentBudget());
        }
        if (request.emergencyReserve() != null) {
            createPayload.put("emergency_reserve", request.emergencyReserve());
        }
        createPayload.put("currency", currency);
        createPayload.put("preferred_language", lang);
        if (premises != null) {
            createPayload.put("available_premises", premises);
        }
        createPayload.put("business_type", businessType);
        if (request.businessDescription() != null && !request.businessDescription().isBlank()) {
            createPayload.put("business_description", request.businessDescription().trim());
        }
        if (request.skills() != null && !request.skills().isEmpty()) {
            createPayload.put("skills", request.skills());
        }
        if (request.existingEquipment() != null && !request.existingEquipment().isEmpty()) {
            createPayload.put("existing_equipment", request.existingEquipment());
        }
        createPayload.put("apply_simulated_template", request.applySimulatedTemplate() == null || request.applySimulatedTemplate());

        JsonNode createdV7 = aiClient.createV7Project(createPayload, v7Token);
        String v7ProjectId = createdV7.path("id").asString("").trim();
        if (v7ProjectId.isEmpty()) {
            throw new BadGatewayException("AI planning service returned a project without an id");
        }

        Map<String, Object> genPayload = Map.of(
                "language", lang,
                "use_llm", Boolean.TRUE.equals(request.useLlm()),
                "preserve_manual_edits", false
        );
        JsonNode generated = aiClient.generateV7Plan(v7ProjectId, genPayload, v7Token);

        JsonNode planNode = generated.hasNonNull("plan") ? generated.get("plan") : generated;
        JsonNode swotNode = generated.hasNonNull("swot") ? generated.get("swot") : null;
        JsonNode canvasNode = generated.hasNonNull("canvas") ? generated.get("canvas") : null;
        JsonNode financialNode = generated.hasNonNull("financial") ? generated.get("financial") : null;
        JsonNode marketNode = generated.hasNonNull("market") ? generated.get("market") : null;
        JsonNode roadmapNode = generated.hasNonNull("roadmap") ? generated.get("roadmap") : null;

        // Phase 3: Persist plan artifacts and server-side V7 references in PostgreSQL.
        AiBusinessPlan saved = writeTx.execute(status -> {
            if (request.projectId() != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId());
            }
            AiBusinessPlan entity = new AiBusinessPlan();
            entity.setUserId(userId);
            entity.setProjectId(request.projectId());
            entity.setRequestKey(effectiveRequestKey);
            entity.setTitle(projectName);
            entity.setBusinessName(request.businessName().trim());
            entity.setBusinessCategory(category);
            entity.setProvince(canonicalProvince);
            entity.setLanguage(lang);
            entity.setVersionNo(Math.max(1, generated.path("version").asInt(1)));
            entity.setFastapiV7ProjectId(v7ProjectId);
            entity.setFastapiV7Token(v7Token);
            entity.setPlanJson(planNode);
            entity.setSwotJson(swotNode);
            entity.setCanvasJson(canvasNode);
            entity.setFinancialJson(financialNode);
            entity.setMarketJson(marketNode);
            entity.setRoadmapJson(roadmapNode);
            entity.setAiVersion(generated.path("engine_version").asString("7.1.0"));
            entity.setAiEngine("smartrobor_v7_business_planner");
            entity.setProfitabilityPredictionEnabled(Boolean.FALSE);
            return planRepository.saveAndFlush(entity);
        });
        return AiBusinessPlanResponse.from(saved);
    }

    public List<AiBusinessPlanResponse> listPlans(UUID userId, UUID projectId) {
        return readTx.execute(status -> {
            if (projectId != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, projectId);
                return planRepository.findAllByUserIdAndProjectIdOrderByUpdatedAtDesc(userId, projectId)
                        .stream().map(AiBusinessPlanResponse::from).toList();
            }
            return planRepository.findAllByUserIdOrderByUpdatedAtDesc(userId)
                    .stream().map(AiBusinessPlanResponse::from).toList();
        });
    }

    public AiBusinessPlanResponse getPlan(UUID userId, UUID planId) {
        AiBusinessPlan plan = readTx.execute(status -> loadOwnedPlan(userId, planId));
        return AiBusinessPlanResponse.from(plan);
    }

    public JsonNode getSwot(UUID userId, UUID planId) {
        AiBusinessPlan plan = readTx.execute(status -> loadOwnedPlan(userId, planId));
        if (plan.getSwotJson() != null) {
            return plan.getSwotJson();
        }
        requireFastApiV7Ref(plan);
        JsonNode swot = aiClient.getV7Swot(plan.getFastapiV7ProjectId(), plan.getFastapiV7Token());
        writeTx.executeWithoutResult(status -> {
            AiBusinessPlan owned = loadOwnedPlan(userId, planId);
            owned.setSwotJson(swot);
            planRepository.saveAndFlush(owned);
        });
        return swot;
    }

    public JsonNode updateSwot(UUID userId, UUID planId, JsonNode swotUpdatePayload) {
        if (swotUpdatePayload == null || !swotUpdatePayload.isObject()) {
            throw new BadRequestException("SWOT update JSON payload is required");
        }
        AiBusinessPlan plan = readTx.execute(status -> loadOwnedPlan(userId, planId));
        requireFastApiV7Ref(plan);
        JsonNode updated = aiClient.putV7Swot(plan.getFastapiV7ProjectId(), swotUpdatePayload, plan.getFastapiV7Token());
        writeTx.executeWithoutResult(status -> {
            AiBusinessPlan owned = loadOwnedPlan(userId, planId);
            owned.setSwotJson(updated);
            owned.setVersionNo(owned.getVersionNo() + 1);
            planRepository.saveAndFlush(owned);
        });
        return updated;
    }

    public JsonNode getCanvas(UUID userId, UUID planId) {
        AiBusinessPlan plan = readTx.execute(status -> loadOwnedPlan(userId, planId));
        if (plan.getCanvasJson() != null) {
            return plan.getCanvasJson();
        }
        requireFastApiV7Ref(plan);
        JsonNode canvas = aiClient.getV7Canvas(plan.getFastapiV7ProjectId(), plan.getFastapiV7Token());
        writeTx.executeWithoutResult(status -> {
            AiBusinessPlan owned = loadOwnedPlan(userId, planId);
            owned.setCanvasJson(canvas);
            planRepository.saveAndFlush(owned);
        });
        return canvas;
    }

    public JsonNode updateCanvas(UUID userId, UUID planId, JsonNode canvasUpdatePayload) {
        if (canvasUpdatePayload == null || !canvasUpdatePayload.isObject()) {
            throw new BadRequestException("Business Model Canvas update JSON payload is required");
        }
        AiBusinessPlan plan = readTx.execute(status -> loadOwnedPlan(userId, planId));
        requireFastApiV7Ref(plan);
        JsonNode updated = aiClient.putV7Canvas(plan.getFastapiV7ProjectId(), canvasUpdatePayload, plan.getFastapiV7Token());
        writeTx.executeWithoutResult(status -> {
            AiBusinessPlan owned = loadOwnedPlan(userId, planId);
            owned.setCanvasJson(updated);
            owned.setVersionNo(owned.getVersionNo() + 1);
            planRepository.saveAndFlush(owned);
        });
        return updated;
    }

    public JsonNode generateActionPlan(ActionPlanRequest request) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("business_id", request.businessId().trim());
        if (request.profile() != null) {
            payload.put("profile", decisionSupportService.toFastApiProfile(request.profile()));
        }
        if (request.language() != null && !request.language().isBlank()) {
            payload.put("language", normalizeLang(request.language(), "en"));
        }
        return aiClient.generateActionPlanV75(payload);
    }

    public BinaryExportPayload exportPlanDocument(
            UUID userId,
            UUID planId,
            String format,
            String language,
            String canvasFormat
    ) {
        AiBusinessPlan plan = readTx.execute(status -> loadOwnedPlan(userId, planId));
        requireFastApiV7Ref(plan);
        String effectiveLang = (language != null && !language.isBlank())
                ? normalizeLang(language, plan.getLanguage())
                : plan.getLanguage();
        return aiClient.exportV7Document(
                plan.getFastapiV7ProjectId(),
                format,
                effectiveLang,
                canvasFormat,
                plan.getFastapiV7Token()
        );
    }

    private AiBusinessPlan loadOwnedPlan(UUID userId, UUID planId) {
        AiBusinessPlan plan = planRepository.findById(planId)
                .orElseThrow(() -> new ResourceNotFoundException("AI business plan not found"));
        if (!plan.getUserId().equals(userId)) {
            throw new ForbiddenException("You do not have access to this AI business plan");
        }
        return plan;
    }

    private void requireFastApiV7Ref(AiBusinessPlan plan) {
        if (plan.getFastapiV7ProjectId() == null || plan.getFastapiV7ProjectId().isBlank()
                || plan.getFastapiV7Token() == null || plan.getFastapiV7Token().isBlank()) {
            throw new BadRequestException("This business plan does not have an active FastAPI V7 export session");
        }
    }

    private void validateBudgetAndReserve(BigDecimal budget, BigDecimal reserve) {
        if (budget != null && (budget.compareTo(BigDecimal.ZERO) < 0 || budget.compareTo(MAX_MONETARY) > 0)) {
            throw new BadRequestException("investmentBudget must be between 0 and " + MAX_MONETARY.toPlainString());
        }
        if (reserve != null && (reserve.compareTo(BigDecimal.ZERO) < 0 || reserve.compareTo(MAX_MONETARY) > 0)) {
            throw new BadRequestException("emergencyReserve must be between 0 and " + MAX_MONETARY.toPlainString());
        }
        if (budget != null && reserve != null && reserve.compareTo(budget) > 0) {
            throw new BadRequestException("emergencyReserve cannot exceed investmentBudget");
        }
    }

    private String normalizeLang(String raw, String fallback) {
        if (raw == null || raw.isBlank()) {
            return fallback;
        }
        String normalized = raw.trim().toLowerCase(Locale.ROOT);
        if (!ALLOWED_LANGS.contains(normalized)) {
            throw new BadRequestException("language must be 'km' or 'en'");
        }
        return normalized;
    }

    private String normalizeCurrency(String raw) {
        if (raw == null || raw.isBlank()) {
            return "USD";
        }
        String upper = raw.trim().toUpperCase(Locale.ROOT);
        if (!ALLOWED_CURRENCIES.contains(upper)) {
            throw new BadRequestException("currency must be 'USD' or 'KHR'");
        }
        return upper;
    }

    private String normalizeV7Premises(String raw) {
        if (raw == null || raw.isBlank()) {
            return null;
        }
        String normalized = raw.trim().toLowerCase(Locale.ROOT);
        if ("mobile".equals(normalized)) {
            return "rent";
        }
        if (!ALLOWED_V7_PREMISES.contains(normalized)) {
            throw new BadRequestException("availablePremises must be one of " + ALLOWED_V7_PREMISES);
        }
        return normalized;
    }

    private String normalizeBusinessType(String raw) {
        if (raw == null || raw.isBlank()) {
            return "PHYSICAL";
        }
        String upper = raw.trim().toUpperCase(Locale.ROOT);
        if (!ALLOWED_BUSINESS_TYPES.contains(upper)) {
            throw new BadRequestException("businessType must be one of " + ALLOWED_BUSINESS_TYPES);
        }
        return upper;
    }
}
