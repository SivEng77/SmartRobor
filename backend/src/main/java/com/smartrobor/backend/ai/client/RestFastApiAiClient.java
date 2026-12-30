package com.smartrobor.backend.ai.client;

import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.ai.dto.BinaryExportPayload;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.ai.validation.FastApiV75ResponseValidator;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.util.UriBuilder;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * HTTP adapter for SmartRobor FastAPI AI microservice (machine_learning/).
 * Translates FastAPI status codes and network failures into standard SmartRobor API exceptions,
 * enforces scientific invariants (profitability ML strictly disabled), and never logs secrets or prompts.
 */
@Component
public class RestFastApiAiClient implements FastApiAiClient {

    private static final Logger log = LoggerFactory.getLogger(RestFastApiAiClient.class);

    private final RestClient restClient;
    private final RestClient longRunningRestClient;
    private final AiServiceProperties properties;
    private final ObjectMapper objectMapper;
    private final FastApiV75ResponseValidator responseValidator;

    public RestFastApiAiClient(
            RestClient restClient,
            AiServiceProperties properties,
            ObjectMapper objectMapper
    ) {
        this(restClient, restClient, properties, objectMapper, new FastApiV75ResponseValidator());
    }

    public RestFastApiAiClient(
            RestClient restClient,
            AiServiceProperties properties,
            ObjectMapper objectMapper,
            FastApiV75ResponseValidator responseValidator
    ) {
        this(restClient, restClient, properties, objectMapper, responseValidator);
    }

    @Autowired
    public RestFastApiAiClient(
            @Qualifier("aiServiceRestClient") RestClient restClient,
            @Qualifier("aiLongRunningRestClient") RestClient longRunningRestClient,
            AiServiceProperties properties,
            ObjectMapper objectMapper,
            FastApiV75ResponseValidator responseValidator
    ) {
        this.restClient = restClient;
        this.longRunningRestClient = longRunningRestClient != null ? longRunningRestClient : restClient;
        this.properties = properties;
        this.objectMapper = objectMapper;
        this.responseValidator = responseValidator;
    }

    @Override
    public JsonNode recommendV75(FastApiRecommendRequest request) {
        requireEnabled("AI recommendation service is currently disabled");

        try {
            JsonNode response = restClient.post()
                    .uri("/api/v7_5/recommend")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(request)
                    .retrieve()
                    .body(JsonNode.class);

            // Validate full FastAPI V7.5 response contract and scientific invariants at the HTTP boundary
            // so malformed JSON (e.g. {}) or prohibited profitability claims always map to HTTP 502.
            responseValidator.validateRecommendResponse(response, request.topN());
            return response;
        } catch (RestClientResponseException ex) {
            throw mapHttpError("/api/v7_5/recommend", ex, "AI service rejected project profile", "AI recommendation service");
        } catch (ResourceAccessException ex) {
            log.warn("FastAPI /api/v7_5/recommend unreachable: {}", ex.getMessage());
            throw new ServiceUnavailableException("AI recommendation service is unreachable or timed out");
        } catch (RuntimeException ex) {
            rethrowKnownApiExceptions(ex);
            log.warn("Failed to parse FastAPI /api/v7_5/recommend response: {}", ex.getClass().getSimpleName());
            throw new BadGatewayException("AI service returned an unreadable response");
        }
    }

    @Override
    public AiHealthResponse checkHealth() {
        if (!properties.isEnabled()) {
            return new AiHealthResponse("DISABLED", null, "AI service integration is disabled by configuration");
        }

        try {
            JsonNode body = restClient.get()
                    .uri("/health")
                    .retrieve()
                    .body(JsonNode.class);
            String status = body != null && body.hasNonNull("status") ? body.path("status").asString() : "unknown";
            String engine = body != null && body.hasNonNull("engine") ? body.path("engine").asString() : null;
            String upstreamMessage = body != null && body.hasNonNull("message")
                    ? sanitizeMessage(body.path("message").asString())
                    : null;
            boolean healthy = "healthy".equalsIgnoreCase(status) || "ok".equalsIgnoreCase(status);
            String degradedDetail = upstreamMessage != null && !upstreamMessage.isBlank()
                    ? upstreamMessage
                    : "AI service reported status: " + status;
            return new AiHealthResponse(
                    healthy ? "UP" : "DEGRADED",
                    engine,
                    healthy ? "Connected to SmartRobor FastAPI AI service" : degradedDetail
            );
        } catch (RestClientResponseException ex) {
            return new AiHealthResponse("DOWN", null, "AI service health check returned HTTP " + ex.getStatusCode().value());
        } catch (ResourceAccessException ex) {
            return new AiHealthResponse("DOWN", null, "AI service is unreachable");
        } catch (RuntimeException ex) {
            return new AiHealthResponse("DOWN", null, "AI service health response could not be parsed");
        }
    }

    @Override
    public JsonNode getDiagnosticsV75() {
        return getJson(restClient, "/api/v7_5/diagnostics", Map.of(), null);
    }

    @Override
    public JsonNode getLlmHealthV73() {
        return getJson(restClient, "/api/v7_3/llm/health", Map.of(), null);
    }

    @Override
    public JsonNode validateProfileV75(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_5/profile/validate", payload, null, null);
    }

    @Override
    public JsonNode listBusinessesV75(String category, String mode, String evidenceQuality, String query) {
        Map<String, Object> params = new LinkedHashMap<>();
        putIfText(params, "category", category);
        putIfText(params, "mode", mode);
        putIfText(params, "evidence_quality", evidenceQuality);
        putIfText(params, "q", query);
        return getJson(restClient, "/api/v7_5/businesses", params, null);
    }

    @Override
    public JsonNode compareBusinessesV75(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_5/business/compare", payload, null, null);
    }

    @Override
    public JsonNode computeFinancialScenariosV75(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_5/financial/scenarios", payload, null, null);
    }

    @Override
    public JsonNode runFinancialWhatIfV75(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_5/financial/what-if", payload, null, null);
    }

    @Override
    public JsonNode assessRiskV75(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_5/risk/assess", payload, null, null);
    }

    @Override
    public JsonNode analyzeMarketV75(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_5/market/analyze", payload, null, null);
    }

    @Override
    public JsonNode generateActionPlanV75(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_5/action-plan", payload, null, null);
    }

    @Override
    public JsonNode listProvincesV2() {
        return getJson(restClient, "/api/v2/locations/provinces", Map.of(), null);
    }

    @Override
    public JsonNode resolveLocationV2(double latitude, double longitude, int radiusM) {
        Map<String, Object> body = Map.of(
                "latitude", latitude,
                "longitude", longitude,
                "radius_m", radiusM
        );
        return postJson(restClient, "/api/v2/locations/resolve", body, null, null);
    }

    @Override
    public JsonNode searchDirectoryV4(Map<String, Object> queryParams) {
        return getJson(restClient, "/api/v4/businesses", queryParams != null ? queryParams : Map.of(), null);
    }

    @Override
    public JsonNode nearbyDirectoryV4(Map<String, Object> queryParams) {
        return getJson(restClient, "/api/v4/businesses/nearby", queryParams != null ? queryParams : Map.of(), null);
    }

    @Override
    public JsonNode getDirectoryStatisticsV4() {
        return getJson(restClient, "/api/v4/businesses/statistics", Map.of(), null);
    }

    @Override
    public JsonNode searchMocV73(String query, String province, String category, int page, int size) {
        Map<String, Object> params = new LinkedHashMap<>();
        putIfText(params, "q", query);
        putIfText(params, "province", province);
        putIfText(params, "category", category);
        params.put("page", page);
        params.put("size", size);
        return getJson(restClient, "/api/v7_3/data/moc/search", params, null);
    }

    @Override
    public JsonNode chatV76(Map<String, Object> payload, String sr6SessionToken, boolean useLongTimeout) {
        RestClient client = useLongTimeout ? longRunningRestClient : restClient;
        String cookieHeader = (sr6SessionToken != null && !sr6SessionToken.isBlank())
                ? "sr6=" + sr6SessionToken.trim()
                : null;
        return postJson(client, "/api/v7_6/chat", payload, null, cookieHeader);
    }

    @Override
    public JsonNode analyzeNluV76(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_6/nlu/analyze", payload, null, null);
    }

    @Override
    public JsonNode searchRagV76(Map<String, Object> payload) {
        return postJson(restClient, "/api/v7_6/rag/search", payload, null, null);
    }

    @Override
    public JsonNode mintV7Session() {
        return postJson(restClient, "/api/v7/auth/session", null, null, null);
    }

    @Override
    public JsonNode createV7Project(Map<String, Object> payload, String v7Token) {
        return postJson(restClient, "/api/v7/projects", payload, v7Token, null);
    }

    @Override
    public JsonNode generateV7Plan(String v7ProjectId, Map<String, Object> payload, String v7Token) {
        return postJson(longRunningRestClient, "/api/v7/projects/" + v7ProjectId + "/generate", payload, v7Token, null);
    }

    @Override
    public JsonNode getV7Swot(String v7ProjectId, String v7Token) {
        return getJson(restClient, "/api/v7/projects/" + v7ProjectId + "/swot", Map.of(), v7Token);
    }

    @Override
    public JsonNode putV7Swot(String v7ProjectId, JsonNode payload, String v7Token) {
        return putJson(restClient, "/api/v7/projects/" + v7ProjectId + "/swot", payload, v7Token);
    }

    @Override
    public JsonNode getV7Canvas(String v7ProjectId, String v7Token) {
        return getJson(restClient, "/api/v7/projects/" + v7ProjectId + "/canvas", Map.of(), v7Token);
    }

    @Override
    public JsonNode putV7Canvas(String v7ProjectId, JsonNode payload, String v7Token) {
        return putJson(restClient, "/api/v7/projects/" + v7ProjectId + "/canvas", payload, v7Token);
    }

    @Override
    public BinaryExportPayload exportV7Document(
            String v7ProjectId,
            String format,
            String language,
            String canvasFormat,
            String v7Token
    ) {
        requireEnabled("AI document export service is currently disabled");
        String normalizedFormat = format == null ? "" : format.trim().toLowerCase(Locale.ROOT);
        String path;
        Map<String, Object> body = null;
        String defaultMediaType;
        String defaultFilename;

        switch (normalizedFormat) {
            case "json" -> {
                path = "/api/v7/projects/" + v7ProjectId + "/export/json";
                defaultMediaType = MediaType.APPLICATION_JSON_VALUE;
                defaultFilename = "smartrobor-plan.json";
            }
            case "docx" -> {
                path = "/api/v7/projects/" + v7ProjectId + "/export/docx";
                body = Map.of("language", normalizeLang(language));
                defaultMediaType = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
                defaultFilename = "smartrobor-plan.docx";
            }
            case "xlsx" -> {
                path = "/api/v7/projects/" + v7ProjectId + "/export/xlsx";
                defaultMediaType = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
                defaultFilename = "smartrobor-financials.xlsx";
            }
            case "pdf" -> {
                path = "/api/v7/projects/" + v7ProjectId + "/export/pdf";
                body = Map.of("language", normalizeLang(language));
                defaultMediaType = MediaType.APPLICATION_PDF_VALUE;
                defaultFilename = "smartrobor-plan.pdf";
            }
            case "canvas" -> {
                String cfmt = "pdf".equalsIgnoreCase(canvasFormat) ? "pdf" : "png";
                path = "/api/v7/projects/" + v7ProjectId + "/export/canvas";
                body = Map.of("language", normalizeLang(language), "canvas_format", cfmt);
                defaultMediaType = "pdf".equals(cfmt) ? MediaType.APPLICATION_PDF_VALUE : MediaType.IMAGE_PNG_VALUE;
                defaultFilename = "smartrobor-canvas." + cfmt;
            }
            case "swot" -> {
                path = "/api/v7_1/projects/" + v7ProjectId + "/export/swot";
                body = Map.of("language", normalizeLang(language));
                defaultMediaType = MediaType.IMAGE_PNG_VALUE;
                defaultFilename = "smartrobor-swot.png";
            }
            default -> throw new BadRequestException(
                    "Unsupported export format '" + format + "'. Allowed formats: json, docx, xlsx, pdf, canvas, swot"
            );
        }

        try {
            RestClient.RequestBodySpec spec = longRunningRestClient.post()
                    .uri(path)
                    .header(HttpHeaders.ACCEPT, "*/*");
            if (v7Token != null && !v7Token.isBlank()) {
                spec.header("X-V7-Token", v7Token);
            }
            if (body != null) {
                spec.contentType(MediaType.APPLICATION_JSON).body(body);
            }
            ResponseEntity<byte[]> entity = spec.retrieve().toEntity(byte[].class);
            byte[] bytes = entity.getBody();
            if (bytes == null || bytes.length == 0) {
                throw new BadGatewayException("AI export service returned an empty document");
            }
            String contentType = entity.getHeaders().getContentType() != null
                    ? entity.getHeaders().getContentType().toString()
                    : defaultMediaType;
            String filename = extractFilename(entity.getHeaders().getFirst(HttpHeaders.CONTENT_DISPOSITION))
                    .orElse(defaultFilename);
            return new BinaryExportPayload(bytes, contentType, filename);
        } catch (RestClientResponseException ex) {
            throw mapHttpError(path, ex, "AI export service rejected request", "AI export service");
        } catch (ResourceAccessException ex) {
            log.warn("FastAPI {} unreachable: {}", path, ex.getMessage());
            throw new ServiceUnavailableException("AI export service is unreachable or timed out");
        } catch (RuntimeException ex) {
            rethrowKnownApiExceptions(ex);
            log.warn("Failed to process FastAPI {} export response: {}", path, ex.getClass().getSimpleName());
            throw new BadGatewayException("AI export service returned an unreadable response");
        }
    }

    private JsonNode getJson(RestClient client, String path, Map<String, Object> queryParams, String v7Token) {
        requireEnabled("AI service is currently disabled");
        try {
            RestClient.RequestHeadersSpec<?> spec = client.get()
                    .uri(uriBuilder -> buildUri(uriBuilder, path, queryParams));
            if (v7Token != null && !v7Token.isBlank()) {
                spec.header("X-V7-Token", v7Token);
            }
            JsonNode response = spec.retrieve().body(JsonNode.class);
            return enforceScientificInvariants(response, path);
        } catch (RestClientResponseException ex) {
            throw mapHttpError(path, ex, "AI service rejected query parameters", "AI service");
        } catch (ResourceAccessException ex) {
            log.warn("FastAPI {} unreachable: {}", path, ex.getMessage());
            throw new ServiceUnavailableException("AI service is unreachable or timed out");
        } catch (RuntimeException ex) {
            rethrowKnownApiExceptions(ex);
            log.warn("Failed to parse FastAPI {} response: {}", path, ex.getClass().getSimpleName());
            throw new BadGatewayException("AI service returned an unreadable response");
        }
    }

    private JsonNode postJson(
            RestClient client,
            String path,
            Object body,
            String v7Token,
            String cookieHeader
    ) {
        requireEnabled("AI service is currently disabled");
        try {
            RestClient.RequestBodySpec spec = client.post().uri(path);
            if (v7Token != null && !v7Token.isBlank()) {
                spec.header("X-V7-Token", v7Token);
            }
            if (cookieHeader != null && !cookieHeader.isBlank()) {
                spec.header(HttpHeaders.COOKIE, cookieHeader);
            }
            if (body != null) {
                spec.contentType(MediaType.APPLICATION_JSON).body(body);
            }
            JsonNode response = spec.retrieve().body(JsonNode.class);
            return enforceScientificInvariants(response, path);
        } catch (RestClientResponseException ex) {
            throw mapHttpError(path, ex, "AI service rejected request", "AI service");
        } catch (ResourceAccessException ex) {
            log.warn("FastAPI {} unreachable: {}", path, ex.getMessage());
            throw new ServiceUnavailableException("AI service is unreachable or timed out");
        } catch (RuntimeException ex) {
            rethrowKnownApiExceptions(ex);
            log.warn("Failed to parse FastAPI {} response: {}", path, ex.getClass().getSimpleName());
            throw new BadGatewayException("AI service returned an unreadable response");
        }
    }

    private JsonNode putJson(RestClient client, String path, Object body, String v7Token) {
        requireEnabled("AI service is currently disabled");
        try {
            RestClient.RequestBodySpec spec = client.put().uri(path);
            if (v7Token != null && !v7Token.isBlank()) {
                spec.header("X-V7-Token", v7Token);
            }
            if (body != null) {
                spec.contentType(MediaType.APPLICATION_JSON).body(body);
            }
            JsonNode response = spec.retrieve().body(JsonNode.class);
            return enforceScientificInvariants(response, path);
        } catch (RestClientResponseException ex) {
            throw mapHttpError(path, ex, "AI service rejected update", "AI service");
        } catch (ResourceAccessException ex) {
            log.warn("FastAPI {} unreachable: {}", path, ex.getMessage());
            throw new ServiceUnavailableException("AI service is unreachable or timed out");
        } catch (RuntimeException ex) {
            rethrowKnownApiExceptions(ex);
            log.warn("Failed to parse FastAPI {} response: {}", path, ex.getClass().getSimpleName());
            throw new BadGatewayException("AI service returned an unreadable response");
        }
    }

    private java.net.URI buildUri(UriBuilder uriBuilder, String path, Map<String, Object> queryParams) {
        UriBuilder builder = uriBuilder.path(path);
        if (queryParams != null) {
            for (Map.Entry<String, Object> entry : queryParams.entrySet()) {
                if (entry.getValue() != null) {
                    builder.queryParam(entry.getKey(), entry.getValue());
                }
            }
        }
        return builder.build();
    }

    private JsonNode enforceScientificInvariants(JsonNode response, String path) {
        if (response == null || response.isMissingNode() || response.isNull()) {
            throw new BadGatewayException("AI service returned an empty JSON response for " + path);
        }
        if (response.isObject()) {
            if (response.has("profitability_prediction_enabled")) {
                JsonNode flag = response.get("profitability_prediction_enabled");
                if (!flag.isBoolean() || flag.asBoolean()) {
                    throw new BadGatewayException(
                            "AI service violated scientific invariant: profitability_prediction_enabled must be false"
                    );
                }
            }
            if (response.hasNonNull("predicted_profitability")) {
                throw new BadGatewayException(
                        "AI service violated scientific invariant: predicted_profitability must be null"
                );
            }
        }
        return response;
    }

    private RuntimeException mapHttpError(
            String path,
            RestClientResponseException ex,
            String badRequestPrefix,
            String serviceLabel
    ) {
        int status = ex.getStatusCode().value();
        String detail = extractFastApiDetail(ex.getResponseBodyAsString());
        if (status == 400 || status == 422) {
            return new BadRequestException(detail != null ? badRequestPrefix + ": " + detail : badRequestPrefix);
        }
        if (status == 404) {
            return new ResourceNotFoundException(detail != null ? detail : "Requested AI resource was not found");
        }
        if (status == 409) {
            return new ConflictException(detail != null ? detail : "Conflict updating AI resource");
        }
        if (status == 503) {
            log.warn("FastAPI {} not ready (HTTP 503)", path);
            return new ServiceUnavailableException(detail != null
                    ? serviceLabel + " is not ready: " + detail
                    : serviceLabel + " is currently unavailable");
        }
        log.warn("FastAPI {} failed with HTTP {}", path, status);
        return new BadGatewayException("AI service returned HTTP " + status);
    }

    private void requireEnabled(String message) {
        if (!properties.isEnabled()) {
            throw new ServiceUnavailableException(message);
        }
    }

    private void rethrowKnownApiExceptions(RuntimeException ex) {
        if (ex instanceof BadGatewayException
                || ex instanceof BadRequestException
                || ex instanceof ServiceUnavailableException
                || ex instanceof ResourceNotFoundException
                || ex instanceof ConflictException) {
            throw ex;
        }
    }

    private void putIfText(Map<String, Object> target, String key, String value) {
        if (value != null && !value.isBlank()) {
            target.put(key, value.trim());
        }
    }

    private String normalizeLang(String lang) {
        return "km".equalsIgnoreCase(lang) ? "km" : "en";
    }

    private Optional<String> extractFilename(String contentDisposition) {
        if (contentDisposition == null || contentDisposition.isBlank()) {
            return Optional.empty();
        }
        int idx = contentDisposition.indexOf("filename=");
        if (idx < 0) {
            return Optional.empty();
        }
        String raw = contentDisposition.substring(idx + "filename=".length()).trim();
        if (raw.startsWith("\"") && raw.endsWith("\"") && raw.length() >= 2) {
            raw = raw.substring(1, raw.length() - 1);
        }
        int semi = raw.indexOf(';');
        if (semi >= 0) {
            raw = raw.substring(0, semi).trim();
        }
        return raw.isBlank() ? Optional.empty() : Optional.of(raw);
    }

    private String extractFastApiDetail(String rawBody) {
        if (rawBody == null || rawBody.isBlank()) {
            return null;
        }
        try {
            JsonNode root = objectMapper.readTree(rawBody);
            JsonNode detail = root.path("detail");
            if (detail.isString() && !detail.asString().isBlank()) {
                return sanitizeMessage(detail.asString());
            }
            if (detail.isArray() && !detail.isEmpty()) {
                JsonNode first = detail.get(0);
                String msg = first.path("msg").asString("");
                if (!msg.isBlank()) {
                    return sanitizeMessage(msg);
                }
            }
        } catch (RuntimeException ignored) {
            // Fall back to generic message when error body is not JSON.
        }
        return null;
    }

    private String sanitizeMessage(String raw) {
        String trimmed = raw.trim();
        return trimmed.length() > 300 ? trimmed.substring(0, 300) : trimmed;
    }
}
