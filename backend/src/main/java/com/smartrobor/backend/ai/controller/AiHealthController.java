package com.smartrobor.backend.ai.controller;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.common.api.ApiResponse;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Exposes FastAPI AI microservice connectivity status to authenticated clients and diagnostics.
 */
@RestController
@RequestMapping("/api/v1/ai")
public class AiHealthController {

    private final FastApiAiClient aiClient;

    public AiHealthController(FastApiAiClient aiClient) {
        this.aiClient = aiClient;
    }

    @GetMapping("/health")
    public ResponseEntity<ApiResponse<AiHealthResponse>> health() {
        return ResponseEntity.ok(ApiResponse.ok(aiClient.checkHealth()));
    }
}
