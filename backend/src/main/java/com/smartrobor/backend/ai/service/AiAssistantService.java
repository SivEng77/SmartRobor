package com.smartrobor.backend.ai.service;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.dto.AiChatMessageResponse;
import com.smartrobor.backend.ai.dto.AiConversationResponse;
import com.smartrobor.backend.ai.dto.ChatTurnResponse;
import com.smartrobor.backend.ai.dto.CreateConversationRequest;
import com.smartrobor.backend.ai.dto.NluAnalyzeRequest;
import com.smartrobor.backend.ai.dto.RagSearchRequest;
import com.smartrobor.backend.ai.dto.SendChatMessageRequest;
import com.smartrobor.backend.ai.model.AiChatMessage;
import com.smartrobor.backend.ai.model.AiConversation;
import com.smartrobor.backend.ai.repository.AiChatMessageRepository;
import com.smartrobor.backend.ai.repository.AiConversationRepository;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.service.OwnedProjectLoader;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.HexFormat;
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
import tools.jackson.databind.node.ObjectNode;

/**
 * Manages owner-isolated bilingual AI assistant conversations, persistent chat history in PostgreSQL,
 * per-conversation FastAPI V7.6 session memory tokens, Khmer/English NLU analysis, and Hybrid RAG search.
 */
@Service
public class AiAssistantService {

    private static final SecureRandom SECURE_RANDOM = new SecureRandom();
    private static final Set<String> ALLOWED_LANGS = Set.of("km", "en");
    private static final Set<String> ALLOWED_RESPONSE_MODES = Set.of("concise", "detailed", "beginner", "research");
    private static final Set<Integer> ALLOWED_TOP_N = Set.of(1, 2, 3, 5, 10);
    private static final Set<String> ALLOWED_RAG_METHODS = Set.of(
            "bm25_only",
            "dense_only",
            "existing_hybrid",
            "rrf_hybrid",
            "rrf_filtered"
    );

    private final AiConversationRepository conversationRepository;
    private final AiChatMessageRepository messageRepository;
    private final BusinessProjectRepository projectRepository;
    private final FastApiAiClient aiClient;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate readTx;
    private final TransactionTemplate writeTx;

    public AiAssistantService(
            AiConversationRepository conversationRepository,
            AiChatMessageRepository messageRepository,
            BusinessProjectRepository projectRepository,
            FastApiAiClient aiClient,
            ObjectMapper objectMapper,
            PlatformTransactionManager transactionManager
    ) {
        this.conversationRepository = conversationRepository;
        this.messageRepository = messageRepository;
        this.projectRepository = projectRepository;
        this.aiClient = aiClient;
        this.objectMapper = objectMapper;
        this.readTx = new TransactionTemplate(transactionManager);
        this.readTx.setReadOnly(true);
        this.writeTx = new TransactionTemplate(transactionManager);
    }

    public AiConversationResponse createConversation(UUID userId, CreateConversationRequest rawRequest) {
        CreateConversationRequest request = rawRequest != null
                ? rawRequest
                : new CreateConversationRequest(null, null, null);
        String lang = normalizeLang(request.language(), "km");
        String title = (request.title() != null && !request.title().isBlank())
                ? request.title().trim()
                : ("km".equals(lang) ? "ការសន្ទនា AI ថ្មី" : "New AI Consultation");

        AiConversation saved = writeTx.execute(status -> {
            if (request.projectId() != null) {
                OwnedProjectLoader.loadOwnedProject(projectRepository, userId, request.projectId());
            }
            AiConversation conv = new AiConversation();
            conv.setUserId(userId);
            conv.setProjectId(request.projectId());
            conv.setTitle(title);
            conv.setLanguage(lang);
            conv.setFastapiSessionToken(generateHexToken64());
            conv.setStatus("ACTIVE");
            return conversationRepository.saveAndFlush(conv);
        });
        return AiConversationResponse.from(saved, List.of());
    }

    public List<AiConversationResponse> listConversations(UUID userId) {
        return readTx.execute(status -> conversationRepository.findAllByUserIdOrderByUpdatedAtDesc(userId)
                .stream()
                .map(conv -> AiConversationResponse.from(conv, null))
                .toList());
    }

    public AiConversationResponse getConversation(UUID userId, UUID conversationId) {
        return readTx.execute(status -> {
            AiConversation conv = loadOwnedConversation(userId, conversationId);
            List<AiChatMessageResponse> messages = messageRepository
                    .findAllByConversationIdOrderByCreatedAtAsc(conv.getId())
                    .stream()
                    .map(AiChatMessageResponse::from)
                    .toList();
            return AiConversationResponse.from(conv, messages);
        });
    }

    public void deleteConversation(UUID userId, UUID conversationId) {
        writeTx.executeWithoutResult(status -> {
            AiConversation conv = loadOwnedConversation(userId, conversationId);
            conversationRepository.delete(conv);
        });
    }

    public ChatTurnResponse sendMessage(
            UUID userId,
            UUID conversationId,
            SendChatMessageRequest request,
            UUID headerRequestKey
    ) {
        if (request == null || request.message() == null || request.message().isBlank()) {
            throw new BadRequestException("message is required");
        }
        String trimmedMessage = request.message().trim();
        UUID effectiveRequestKey = request.requestKey() != null ? request.requestKey() : headerRequestKey;
        String responseMode = normalizeResponseMode(request.responseMode());
        int topN = request.topN() != null ? request.topN() : 5;
        if (!ALLOWED_TOP_N.contains(topN)) {
            throw new BadRequestException("topN must be one of 1, 2, 3, 5, or 10");
        }
        boolean useLlm = Boolean.TRUE.equals(request.useLlm());

        // Phase 1: Verify conversation ownership and check idempotency replay without holding DB lock during HTTP I/O.
        ConversationContext ctx = readTx.execute(status -> {
            AiConversation conv = loadOwnedConversation(userId, conversationId);
            if (effectiveRequestKey != null) {
                Optional<AiChatMessage> existingUser = messageRepository
                        .findByConversationIdAndRequestKeyAndRole(conversationId, effectiveRequestKey, "USER");
                Optional<AiChatMessage> existingAssistant = messageRepository
                        .findByConversationIdAndRequestKeyAndRole(conversationId, effectiveRequestKey, "ASSISTANT");
                if (existingUser.isPresent() && existingAssistant.isPresent()) {
                    return new ConversationContext(
                            conv.getId(),
                            conv.getFastapiSessionToken(),
                            conv.getLanguage(),
                            conv.getMemorySummaryJson(),
                            new ChatTurnResponse(
                                    conv.getId(),
                                    AiChatMessageResponse.from(existingUser.get()),
                                    AiChatMessageResponse.from(existingAssistant.get()),
                                    conv.getMemorySummaryJson(),
                                    true
                            )
                    );
                }
            }
            return new ConversationContext(
                    conv.getId(),
                    conv.getFastapiSessionToken(),
                    conv.getLanguage(),
                    conv.getMemorySummaryJson(),
                    null
            );
        });

        if (ctx.replay() != null) {
            return ctx.replay();
        }

        String requestedLang = request.language() != null && !request.language().isBlank()
                ? normalizeLang(request.language(), ctx.defaultLanguage())
                : null;

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("message", trimmedMessage);
        if (requestedLang != null) {
            payload.put("language", requestedLang);
        }
        payload.put("response_mode", responseMode);
        payload.put("use_llm", useLlm);
        payload.put("top_n", topN);

        // Phase 2: Call FastAPI V7.6 chat with per-conversation server-side sr6 session cookie.
        JsonNode aiResponse = aiClient.chatV76(payload, ctx.fastapiSessionToken(), useLlm);

        String resolvedLang = normalizeLang(aiResponse.path("language").asString(ctx.defaultLanguage()), ctx.defaultLanguage());
        String answer = extractAnswerText(aiResponse);
        String intent = textOrNull(aiResponse, "intent");
        String generationMode = textOrNull(aiResponse, "generation_mode");
        String aiVersion = firstText(aiResponse, "version", "7.6.2");
        String aiEngine = firstText(aiResponse, "engine", "smartrobor_v7_6");
        JsonNode memorySummary = aiResponse.hasNonNull("memory_summary") ? aiResponse.get("memory_summary") : null;

        ObjectNode metadata = objectMapper.createObjectNode();
        copyIfPresent(aiResponse, metadata, "disclaimer", "disclaimer");
        copyIfPresent(aiResponse, metadata, "recommendations", "recommendations");
        copyIfPresent(aiResponse, metadata, "financial_card", "financialCard");
        copyIfPresent(aiResponse, metadata, "citations", "citations");
        copyIfPresent(aiResponse, metadata, "rag_evidence", "ragEvidence");
        copyIfPresent(aiResponse, metadata, "clarification_question", "clarificationQuestion");
        copyIfPresent(aiResponse, metadata, "llm_status", "llmStatus");
        copyIfPresent(aiResponse, metadata, "fallback_reason", "fallbackReason");
        metadata.put("profitabilityPredictionEnabled", false);

        // Phase 3: Persist both turns and update conversation memory snapshot atomically.
        return writeTx.execute(status -> {
            AiConversation conv = loadOwnedConversation(userId, conversationId);
            Instant now = Instant.now();

            AiChatMessage userMsg = new AiChatMessage();
            userMsg.setConversationId(conv.getId());
            userMsg.setUserId(userId);
            userMsg.setRequestKey(effectiveRequestKey);
            userMsg.setRole("USER");
            userMsg.setContent(trimmedMessage);
            userMsg.setLanguage(requestedLang != null ? requestedLang : resolvedLang);
            userMsg.setProfitabilityPredictionEnabled(Boolean.FALSE);
            userMsg.setCreatedAt(now);

            AiChatMessage assistantMsg = new AiChatMessage();
            assistantMsg.setConversationId(conv.getId());
            assistantMsg.setUserId(userId);
            assistantMsg.setRequestKey(effectiveRequestKey);
            assistantMsg.setRole("ASSISTANT");
            assistantMsg.setContent(answer);
            assistantMsg.setLanguage(resolvedLang);
            assistantMsg.setIntent(intent);
            assistantMsg.setGenerationMode(generationMode);
            assistantMsg.setAiVersion(aiVersion);
            assistantMsg.setAiEngine(aiEngine);
            assistantMsg.setProfitabilityPredictionEnabled(Boolean.FALSE);
            assistantMsg.setMetadataJson(metadata);
            assistantMsg.setCreatedAt(now.plusMillis(1));

            AiChatMessage savedUser = messageRepository.saveAndFlush(userMsg);
            AiChatMessage savedAssistant = messageRepository.saveAndFlush(assistantMsg);

            conv.setLanguage(resolvedLang);
            if (memorySummary != null) {
                conv.setMemorySummaryJson(memorySummary);
            }
            conv.setLastMessageAt(savedAssistant.getCreatedAt());
            conversationRepository.saveAndFlush(conv);

            return new ChatTurnResponse(
                    conv.getId(),
                    AiChatMessageResponse.from(savedUser),
                    AiChatMessageResponse.from(savedAssistant),
                    conv.getMemorySummaryJson(),
                    false
            );
        });
    }

    public JsonNode analyzeNlu(NluAnalyzeRequest request) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("message", request.message().trim());
        payload.put("has_prior_recs", Boolean.TRUE.equals(request.hasPriorRecs()));
        payload.put("use_semantic_fallback", Boolean.TRUE.equals(request.useSemanticFallback()));
        return aiClient.analyzeNluV76(payload);
    }

    public JsonNode searchRag(RagSearchRequest request) {
        String method = "rrf_filtered";
        if (request.method() != null && !request.method().isBlank()) {
            method = request.method().trim().toLowerCase(Locale.ROOT);
            if (!ALLOWED_RAG_METHODS.contains(method)) {
                throw new BadRequestException("method must be one of " + ALLOWED_RAG_METHODS);
            }
        }
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("query", request.query().trim());
        payload.put("method", method);
        payload.put("k", request.k() != null ? request.k() : 5);
        if (request.province() != null && !request.province().isBlank()) {
            payload.put("province", request.province().trim());
        }
        if (request.sector() != null && !request.sector().isBlank()) {
            payload.put("sector", request.sector().trim());
        }
        if (request.sourceType() != null && !request.sourceType().isBlank()) {
            payload.put("source_type", request.sourceType().trim());
        }
        if (request.language() != null && !request.language().isBlank()) {
            payload.put("language", normalizeLang(request.language(), "en"));
        }
        return aiClient.searchRagV76(payload);
    }

    private AiConversation loadOwnedConversation(UUID userId, UUID conversationId) {
        AiConversation conv = conversationRepository.findById(conversationId)
                .orElseThrow(() -> new ResourceNotFoundException("AI conversation not found"));
        if (!conv.getUserId().equals(userId)) {
            throw new ForbiddenException("You do not have access to this AI conversation");
        }
        return conv;
    }

    private String generateHexToken64() {
        byte[] bytes = new byte[32];
        SECURE_RANDOM.nextBytes(bytes);
        return HexFormat.of().formatHex(bytes);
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

    private String normalizeResponseMode(String raw) {
        if (raw == null || raw.isBlank()) {
            return "detailed";
        }
        String normalized = raw.trim().toLowerCase(Locale.ROOT);
        if (!ALLOWED_RESPONSE_MODES.contains(normalized)) {
            throw new BadRequestException("responseMode must be one of " + ALLOWED_RESPONSE_MODES);
        }
        return normalized;
    }

    private String extractAnswerText(JsonNode aiResponse) {
        for (String key : List.of("answer", "response", "reply", "message")) {
            String val = textOrNull(aiResponse, key);
            if (val != null) {
                return val;
            }
        }
        return "AI response received.";
    }

    private String textOrNull(JsonNode node, String field) {
        if (node == null || !node.hasNonNull(field)) {
            return null;
        }
        String val = node.path(field).asString("").trim();
        return val.isEmpty() ? null : val;
    }

    private String firstText(JsonNode node, String field, String fallback) {
        String val = textOrNull(node, field);
        return val != null ? val : fallback;
    }

    private void copyIfPresent(JsonNode src, ObjectNode dst, String srcKey, String dstKey) {
        if (src.hasNonNull(srcKey)) {
            dst.set(dstKey, src.get(srcKey));
        }
    }

    private record ConversationContext(
            UUID conversationId,
            String fastapiSessionToken,
            String defaultLanguage,
            JsonNode memorySummary,
            ChatTurnResponse replay
    ) {
    }
}
