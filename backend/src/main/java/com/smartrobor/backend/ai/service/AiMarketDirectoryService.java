package com.smartrobor.backend.ai.service;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.dto.MarketAnalyzeRequest;
import com.smartrobor.backend.ai.dto.ResolveLocationRequest;
import com.smartrobor.backend.ai.validation.CambodiaJurisdictionRegistry;
import com.smartrobor.backend.common.exception.BadRequestException;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import org.springframework.stereotype.Service;
import tools.jackson.databind.JsonNode;

/**
 * Provides geographic intelligence, OSM competition analysis, Cambodian business directory (MoC/OSM),
 * and consolidated FastAPI runtime diagnostics while preserving source separation (MoC vs OSM).
 */
@Service
public class AiMarketDirectoryService {

    private static final Set<Integer> ALLOWED_MARKET_RADII = Set.of(500, 1000, 3000, 5000, 10000);
    private static final Set<String> ALLOWED_MOC_MODES = Set.of("search", "similar", "suppliers", "partners");

    private final FastApiAiClient aiClient;

    public AiMarketDirectoryService(FastApiAiClient aiClient) {
        this.aiClient = aiClient;
    }

    public JsonNode getDiagnostics() {
        return aiClient.getDiagnosticsV75();
    }

    public JsonNode getLlmHealth() {
        return aiClient.getLlmHealthV73();
    }

    public JsonNode analyzeMarket(MarketAnalyzeRequest request) {
        if (request == null) {
            throw new BadRequestException("Market analysis request is required");
        }
        if ((request.latitude() == null) != (request.longitude() == null)) {
            throw new BadRequestException("Provide both latitude and longitude together, or omit both");
        }
        int radius = request.radiusM() != null ? request.radiusM() : 1000;
        if (!ALLOWED_MARKET_RADII.contains(radius)) {
            throw new BadRequestException("radiusM must be one of 500, 1000, 3000, 5000, or 10000");
        }
        String canonicalProvince = request.province() != null && !request.province().isBlank()
                ? CambodiaJurisdictionRegistry.validateAndResolveCanonical(request.province())
                : null;
        String mocMode = "search";
        if (request.mocMode() != null && !request.mocMode().isBlank()) {
            mocMode = request.mocMode().trim().toLowerCase(Locale.ROOT);
            if (!ALLOWED_MOC_MODES.contains(mocMode)) {
                throw new BadRequestException("mocMode must be one of " + ALLOWED_MOC_MODES);
            }
        }

        Map<String, Object> payload = new LinkedHashMap<>();
        if (canonicalProvince != null) payload.put("province", canonicalProvince);
        putIfText(payload, "district", request.district());
        putIfText(payload, "commune", request.commune());
        if (request.latitude() != null) payload.put("latitude", request.latitude());
        if (request.longitude() != null) payload.put("longitude", request.longitude());
        payload.put("radius_m", radius);
        putIfText(payload, "business_id", request.businessId());
        putIfText(payload, "category_query", request.categoryQuery());
        putIfText(payload, "moc_query", request.mocQuery());
        putIfText(payload, "moc_registration_id", request.mocRegistrationId());
        payload.put("moc_mode", mocMode);
        return aiClient.analyzeMarketV75(payload);
    }

    public JsonNode listProvinces() {
        return aiClient.listProvincesV2();
    }

    public JsonNode resolveLocation(ResolveLocationRequest request) {
        int radius = request.radiusM() != null ? request.radiusM() : 1000;
        return aiClient.resolveLocationV2(request.latitude(), request.longitude(), radius);
    }

    public JsonNode searchDirectory(
            String query,
            String province,
            String category,
            String source,
            int page,
            int pageSize
    ) {
        validatePagination(page, pageSize, 100);
        Map<String, Object> params = new LinkedHashMap<>();
        putIfText(params, "q", query);
        if (province != null && !province.isBlank()) {
            params.put("province", CambodiaJurisdictionRegistry.validateAndResolveCanonical(province));
        }
        putIfText(params, "category", category);
        if (source != null && !source.isBlank()) {
            String normalized = source.trim();
            if (!"MoC".equalsIgnoreCase(normalized) && !"OSM".equalsIgnoreCase(normalized)) {
                throw new BadRequestException("source must be either 'MoC' or 'OSM'");
            }
            params.put("source", "MoC".equalsIgnoreCase(normalized) ? "MoC" : "OSM");
        }
        params.put("page", page);
        params.put("page_size", pageSize);
        return aiClient.searchDirectoryV4(params);
    }

    public JsonNode nearbyDirectory(
            double latitude,
            double longitude,
            int radiusM,
            String category,
            int page,
            int pageSize
    ) {
        if (radiusM < 1 || radiusM > 50000) {
            throw new BadRequestException("radiusM must be between 1 and 50000");
        }
        validatePagination(page, pageSize, 100);
        Map<String, Object> params = new LinkedHashMap<>();
        params.put("latitude", latitude);
        params.put("longitude", longitude);
        params.put("radius_m", radiusM);
        putIfText(params, "category", category);
        params.put("page", page);
        params.put("page_size", pageSize);
        return aiClient.nearbyDirectoryV4(params);
    }

    public JsonNode getDirectoryStatistics() {
        return aiClient.getDirectoryStatisticsV4();
    }

    public JsonNode searchMoc(String query, String province, String category, int page, int size) {
        validatePagination(page, size, 100);
        String canonicalProvince = province != null && !province.isBlank()
                ? CambodiaJurisdictionRegistry.validateAndResolveCanonical(province)
                : null;
        return aiClient.searchMocV73(query, canonicalProvince, category, page, size);
    }

    private void validatePagination(int page, int size, int maxSize) {
        if (page < 1) {
            throw new BadRequestException("page must be >= 1");
        }
        if (size < 1 || size > maxSize) {
            throw new BadRequestException("pageSize must be between 1 and " + maxSize);
        }
    }

    private void putIfText(Map<String, Object> target, String key, String value) {
        if (value != null && !value.isBlank()) {
            target.put(key, value.trim());
        }
    }
}
