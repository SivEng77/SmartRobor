package com.smartrobor.backend.ai.client;

import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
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
}
