package com.smartrobor.backend.ai.controller;

import com.smartrobor.backend.ai.dto.MarketAnalyzeRequest;
import com.smartrobor.backend.ai.dto.ResolveLocationRequest;
import com.smartrobor.backend.ai.service.AiMarketDirectoryService;
import com.smartrobor.backend.common.api.ApiResponse;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.databind.JsonNode;

/**
 * V8.0 Geographic, Market Competition, Cambodian Business Directory (MoC/OSM),
 * and AI Runtime Diagnostics endpoints.
 */
@RestController
@RequestMapping("/api/v1/ai")
public class AiMarketDirectoryController {

    private final AiMarketDirectoryService service;

    public AiMarketDirectoryController(AiMarketDirectoryService service) {
        this.service = service;
    }

    @GetMapping("/diagnostics")
    public ResponseEntity<ApiResponse<JsonNode>> diagnostics() {
        return ResponseEntity.ok(ApiResponse.ok(service.getDiagnostics()));
    }

    @GetMapping("/llm/health")
    public ResponseEntity<ApiResponse<JsonNode>> llmHealth() {
        return ResponseEntity.ok(ApiResponse.ok(service.getLlmHealth()));
    }

    @PostMapping("/market/analyze")
    public ResponseEntity<ApiResponse<JsonNode>> analyzeMarket(
            @Valid @RequestBody MarketAnalyzeRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.analyzeMarket(request)));
    }

    @GetMapping("/locations/provinces")
    public ResponseEntity<ApiResponse<JsonNode>> listProvinces() {
        return ResponseEntity.ok(ApiResponse.ok(service.listProvinces()));
    }

    @PostMapping("/locations/resolve")
    public ResponseEntity<ApiResponse<JsonNode>> resolveLocation(
            @Valid @RequestBody ResolveLocationRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.resolveLocation(request)));
    }

    @GetMapping("/directory/businesses")
    public ResponseEntity<ApiResponse<JsonNode>> searchDirectory(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) String province,
            @RequestParam(required = false) String category,
            @RequestParam(required = false) String source,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize
    ) {
        return ResponseEntity.ok(ApiResponse.ok(
                service.searchDirectory(q, province, category, source, page, pageSize)
        ));
    }

    @GetMapping("/directory/businesses/nearby")
    public ResponseEntity<ApiResponse<JsonNode>> nearbyDirectory(
            @RequestParam double latitude,
            @RequestParam double longitude,
            @RequestParam(defaultValue = "1000") int radiusM,
            @RequestParam(required = false) String category,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize
    ) {
        return ResponseEntity.ok(ApiResponse.ok(
                service.nearbyDirectory(latitude, longitude, radiusM, category, page, pageSize)
        ));
    }

    @GetMapping("/directory/statistics")
    public ResponseEntity<ApiResponse<JsonNode>> directoryStatistics() {
        return ResponseEntity.ok(ApiResponse.ok(service.getDirectoryStatistics()));
    }

    @GetMapping("/directory/moc/search")
    public ResponseEntity<ApiResponse<JsonNode>> searchMoc(
            @RequestParam(defaultValue = "") String q,
            @RequestParam(required = false) String province,
            @RequestParam(required = false) String category,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        return ResponseEntity.ok(ApiResponse.ok(
                service.searchMoc(q, province, category, page, size)
        ));
    }
}
