package com.smartrobor.backend.ai.client;

import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.ai.dto.BinaryExportPayload;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import java.util.Map;
import tools.jackson.databind.JsonNode;

public interface FastApiAiClient {

    /**
     * Calls FastAPI POST /api/v7_5/recommend and returns the parsed JSON response payload.
     */
    JsonNode recommendV75(FastApiRecommendRequest request);

    /**
     * Probes FastAPI GET /health to verify connectivity between Spring Boot and the AI microservice.
     */
    AiHealthResponse checkHealth();

    /**
     * Probes FastAPI GET /api/v7_5/diagnostics for consolidated runtime, catalog, and LLM diagnostics.
     */
    JsonNode getDiagnosticsV75();

    /**
     * Probes FastAPI GET /api/v7_3/llm/health for local Ollama availability and fallback telemetry.
     */
    JsonNode getLlmHealthV73();

    /**
     * Calls FastAPI POST /api/v7_5/profile/validate.
     */
    JsonNode validateProfileV75(Map<String, Object> payload);

    /**
     * Calls FastAPI GET /api/v7_5/businesses with optional catalog filters.
     */
    JsonNode listBusinessesV75(String category, String mode, String evidenceQuality, String query);

    /**
     * Calls FastAPI POST /api/v7_5/business/compare.
     */
    JsonNode compareBusinessesV75(Map<String, Object> payload);

    /**
     * Calls FastAPI POST /api/v7_5/financial/scenarios.
     */
    JsonNode computeFinancialScenariosV75(Map<String, Object> payload);

    /**
     * Calls FastAPI POST /api/v7_5/financial/what-if.
     */
    JsonNode runFinancialWhatIfV75(Map<String, Object> payload);

    /**
     * Calls FastAPI POST /api/v7_5/risk/assess.
     */
    JsonNode assessRiskV75(Map<String, Object> payload);

    /**
     * Calls FastAPI POST /api/v7_5/market/analyze.
     */
    JsonNode analyzeMarketV75(Map<String, Object> payload);

    /**
     * Calls FastAPI POST /api/v7_5/action-plan.
     */
    JsonNode generateActionPlanV75(Map<String, Object> payload);

    /**
     * Calls FastAPI GET /api/v2/locations/provinces.
     */
    JsonNode listProvincesV2();

    /**
     * Calls FastAPI POST /api/v2/locations/resolve.
     */
    JsonNode resolveLocationV2(double latitude, double longitude, int radiusM);

    /**
     * Calls FastAPI GET /api/v4/businesses with query parameters.
     */
    JsonNode searchDirectoryV4(Map<String, Object> queryParams);

    /**
     * Calls FastAPI GET /api/v4/businesses/nearby with geographic radius parameters.
     */
    JsonNode nearbyDirectoryV4(Map<String, Object> queryParams);

    /**
     * Calls FastAPI GET /api/v4/businesses/statistics.
     */
    JsonNode getDirectoryStatisticsV4();

    /**
     * Calls FastAPI GET /api/v7_3/data/moc/search (MoC FTS5 registry search, zero GPS fabrication).
     */
    JsonNode searchMocV73(String query, String province, String category, int page, int size);

    /**
     * Calls FastAPI POST /api/v7_6/chat using a conversation-scoped server-side sr6 session cookie.
     */
    JsonNode chatV76(Map<String, Object> payload, String sr6SessionToken, boolean useLongTimeout);

    /**
     * Calls FastAPI POST /api/v7_6/nlu/analyze.
     */
    JsonNode analyzeNluV76(Map<String, Object> payload);

    /**
     * Calls FastAPI POST /api/v7_6/rag/search.
     */
    JsonNode searchRagV76(Map<String, Object> payload);

    /**
     * Calls FastAPI POST /api/v7/auth/session to mint a server-signed X-V7-Token.
     */
    JsonNode mintV7Session();

    /**
     * Calls FastAPI POST /api/v7/projects with X-V7-Token isolation.
     */
    JsonNode createV7Project(Map<String, Object> payload, String v7Token);

    /**
     * Calls FastAPI POST /api/v7/projects/{v7ProjectId}/generate with extended timeout.
     */
    JsonNode generateV7Plan(String v7ProjectId, Map<String, Object> payload, String v7Token);

    /**
     * Calls FastAPI GET /api/v7/projects/{v7ProjectId}/swot.
     */
    JsonNode getV7Swot(String v7ProjectId, String v7Token);

    /**
     * Calls FastAPI PUT /api/v7/projects/{v7ProjectId}/swot.
     */
    JsonNode putV7Swot(String v7ProjectId, JsonNode payload, String v7Token);

    /**
     * Calls FastAPI GET /api/v7/projects/{v7ProjectId}/canvas.
     */
    JsonNode getV7Canvas(String v7ProjectId, String v7Token);

    /**
     * Calls FastAPI PUT /api/v7/projects/{v7ProjectId}/canvas.
     */
    JsonNode putV7Canvas(String v7ProjectId, JsonNode payload, String v7Token);

    /**
     * Calls FastAPI V7/V7.1 binary document export endpoints (json, docx, xlsx, pdf, canvas, swot).
     */
    BinaryExportPayload exportV7Document(
            String v7ProjectId,
            String format,
            String language,
            String canvasFormat,
            String v7Token
    );
}
