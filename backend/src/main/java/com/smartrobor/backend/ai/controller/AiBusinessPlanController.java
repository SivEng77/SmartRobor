package com.smartrobor.backend.ai.controller;

import com.smartrobor.backend.ai.dto.ActionPlanRequest;
import com.smartrobor.backend.ai.dto.AiBusinessPlanResponse;
import com.smartrobor.backend.ai.dto.BinaryExportPayload;
import com.smartrobor.backend.ai.dto.GenerateBusinessPlanRequest;
import com.smartrobor.backend.ai.service.AiBusinessPlanService;
import com.smartrobor.backend.common.api.ApiResponse;
import com.smartrobor.backend.security.AuthenticatedUser;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.databind.JsonNode;

/**
 * V8.0 Business Plan Generation, SWOT, Business Model Canvas, 30-Day Action Plan,
 * and Document Export REST API with strict owner isolation.
 */
@RestController
@RequestMapping("/api/v1/ai/plans")
public class AiBusinessPlanController {

    private final AiBusinessPlanService service;

    public AiBusinessPlanController(AiBusinessPlanService service) {
        this.service = service;
    }

    @PostMapping
    public ResponseEntity<ApiResponse<AiBusinessPlanResponse>> generatePlan(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestHeader(value = "X-Request-Key", required = false) UUID headerRequestKey,
            @Valid @RequestBody GenerateBusinessPlanRequest request
    ) {
        AiBusinessPlanResponse saved = service.generatePlan(currentUser.id(), request, headerRequestKey);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(saved, "AI business plan generated and saved successfully"));
    }

    @GetMapping
    public ResponseEntity<ApiResponse<List<AiBusinessPlanResponse>>> listPlans(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestParam(required = false) UUID projectId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.listPlans(currentUser.id(), projectId)));
    }

    @GetMapping("/{planId}")
    public ResponseEntity<ApiResponse<AiBusinessPlanResponse>> getPlan(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID planId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getPlan(currentUser.id(), planId)));
    }

    @GetMapping("/{planId}/swot")
    public ResponseEntity<ApiResponse<JsonNode>> getSwot(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID planId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getSwot(currentUser.id(), planId)));
    }

    @PutMapping("/{planId}/swot")
    public ResponseEntity<ApiResponse<JsonNode>> updateSwot(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID planId,
            @RequestBody JsonNode payload
    ) {
        return ResponseEntity.ok(ApiResponse.ok(
                service.updateSwot(currentUser.id(), planId, payload),
                "SWOT analysis updated successfully"
        ));
    }

    @GetMapping("/{planId}/canvas")
    public ResponseEntity<ApiResponse<JsonNode>> getCanvas(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID planId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getCanvas(currentUser.id(), planId)));
    }

    @PutMapping("/{planId}/canvas")
    public ResponseEntity<ApiResponse<JsonNode>> updateCanvas(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID planId,
            @RequestBody JsonNode payload
    ) {
        return ResponseEntity.ok(ApiResponse.ok(
                service.updateCanvas(currentUser.id(), planId, payload),
                "Business Model Canvas updated successfully"
        ));
    }

    @PostMapping("/action-plan")
    public ResponseEntity<ApiResponse<JsonNode>> generateActionPlan(
            @Valid @RequestBody ActionPlanRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.generateActionPlan(request)));
    }

    @PostMapping("/{planId}/export/{format}")
    public ResponseEntity<byte[]> exportPlanDocument(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID planId,
            @PathVariable String format,
            @RequestParam(required = false) String language,
            @RequestParam(required = false, defaultValue = "png") String canvasFormat
    ) {
        BinaryExportPayload payload = service.exportPlanDocument(
                currentUser.id(), planId, format, language, canvasFormat
        );
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.parseMediaType(payload.contentType()));
        headers.setContentDisposition(ContentDisposition.attachment().filename(payload.filename()).build());
        headers.setCacheControl("no-store");
        return new ResponseEntity<>(payload.content(), headers, HttpStatus.OK);
    }
}
