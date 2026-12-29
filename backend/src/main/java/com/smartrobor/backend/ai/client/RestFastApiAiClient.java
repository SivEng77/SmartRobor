package com.smartrobor.backend.ai.client;

import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.ai.validation.FastApiV75ResponseValidator;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * HTTP adapter for SmartRobor FastAPI AI microservice (machine_learning/).
 * Translates FastAPI status codes and network failures into standard SmartRobor API exceptions.
 */
@Component
public class RestFastApiAiClient implements FastApiAiClient {

    private static final Logger log = LoggerFactory.getLogger(RestFastApiAiClient.class);

    private final RestClient restClient;
    private final AiServiceProperties properties;
    private final ObjectMapper objectMapper;
    private final FastApiV75ResponseValidator responseValidator;

    public RestFastApiAiClient(
            RestClient restClient,
            AiServiceProperties properties,
            ObjectMapper objectMapper
    ) {
        this(restClient, properties, objectMapper, new FastApiV75ResponseValidator());
    }

    @Autowired
    public RestFastApiAiClient(
            @Qualifier("aiServiceRestClient") RestClient restClient,
            AiServiceProperties properties,
            ObjectMapper objectMapper,
            FastApiV75ResponseValidator responseValidator
    ) {
        this.restClient = restClient;
        this.properties = properties;
        this.objectMapper = objectMapper;
        this.responseValidator = responseValidator;
    }

    @Override
    public JsonNode recommendV75(FastApiRecommendRequest request) {
        if (!properties.isEnabled()) {
            throw new ServiceUnavailableException("AI recommendation service is currently disabled");
        }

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
            int status = ex.getStatusCode().value();
            if (status == 400 || status == 422) {
                String detail = extractFastApiDetail(ex.getResponseBodyAsString());
                throw new BadRequestException(detail != null
                        ? "AI service rejected project profile: " + detail
                        : "AI service rejected the project profile inputs");
            }
            if (status == 503) {
                String detail = extractFastApiDetail(ex.getResponseBodyAsString());
                log.warn("FastAPI /api/v7_5/recommend not ready (HTTP 503)");
                throw new ServiceUnavailableException(detail != null
                        ? "AI recommendation service is not ready: " + detail
                        : "AI recommendation service is currently unavailable");
            }
            log.warn("FastAPI /api/v7_5/recommend failed with HTTP {}", status);
            throw new BadGatewayException("AI service returned HTTP " + status);
        } catch (ResourceAccessException ex) {
            log.warn("FastAPI /api/v7_5/recommend unreachable: {}", ex.getMessage());
            throw new ServiceUnavailableException("AI recommendation service is unreachable or timed out");
        } catch (RuntimeException ex) {
            if (ex instanceof BadGatewayException || ex instanceof BadRequestException || ex instanceof ServiceUnavailableException) {
                throw ex;
            }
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
