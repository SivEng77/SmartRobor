package com.smartrobor.backend.ai.controller;

import com.smartrobor.backend.ai.dto.AiFinancialSimulationResponse;
import com.smartrobor.backend.ai.dto.AiRecommendationRequest;
import com.smartrobor.backend.ai.dto.AiRecommendationRunResponse;
import com.smartrobor.backend.ai.dto.AiRiskAssessmentResponse;
import com.smartrobor.backend.ai.dto.AiUserFeedbackResponse;
import com.smartrobor.backend.ai.dto.CompareBusinessesRequest;
import com.smartrobor.backend.ai.dto.CreateAiFeedbackRequest;
import com.smartrobor.backend.ai.dto.FinancialScenariosRequest;
import com.smartrobor.backend.ai.dto.FinancialWhatIfRequest;
import com.smartrobor.backend.ai.dto.RiskAssessRequest;
import com.smartrobor.backend.ai.dto.UserBusinessProfileRequest;
import com.smartrobor.backend.ai.dto.UserBusinessProfileResponse;
import com.smartrobor.backend.ai.service.AiDecisionSupportService;
import com.smartrobor.backend.common.api.ApiResponse;
import com.smartrobor.backend.security.AuthenticatedUser;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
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
 * V8.0 AI Decision Support REST API: profile, recommendations, catalog comparison,
 * financial feasibility/what-if simulations, 12-category risk assessments, and app feedback.
 */
@RestController
@RequestMapping("/api/v1/ai")
public class AiDecisionSupportController {

    private final AiDecisionSupportService service;

    public AiDecisionSupportController(AiDecisionSupportService service) {
        this.service = service;
    }

    // -------------------------------------------------------------------------
    // User Business Profile
    // -------------------------------------------------------------------------

    @GetMapping("/profile")
    public ResponseEntity<ApiResponse<UserBusinessProfileResponse>> getProfile(
            @AuthenticationPrincipal AuthenticatedUser currentUser
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getProfile(currentUser.id())));
    }

    @PutMapping("/profile")
    public ResponseEntity<ApiResponse<UserBusinessProfileResponse>> upsertProfile(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @Valid @RequestBody UserBusinessProfileRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(
                service.upsertProfile(currentUser.id(), request),
                "User business profile saved successfully"
        ));
    }

    @PostMapping("/profile/validate")
    public ResponseEntity<ApiResponse<JsonNode>> validateProfile(
            @Valid @RequestBody UserBusinessProfileRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.validateProfileWithAi(request)));
    }

    // -------------------------------------------------------------------------
    // Recommendations & Business Catalog
    // -------------------------------------------------------------------------

    @PostMapping("/recommendations")
    public ResponseEntity<ApiResponse<AiRecommendationRunResponse>> recommend(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestHeader(value = "X-Request-Key", required = false) UUID headerRequestKey,
            @Valid @RequestBody AiRecommendationRequest request
    ) {
        AiRecommendationRunResponse saved = service.recommend(currentUser.id(), request, headerRequestKey);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(saved, "AI recommendations generated and saved successfully"));
    }

    @GetMapping("/recommendations")
    public ResponseEntity<ApiResponse<List<AiRecommendationRunResponse>>> listRecommendations(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestParam(required = false) UUID projectId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.listRecommendations(currentUser.id(), projectId)));
    }

    @GetMapping("/recommendations/{runId}")
    public ResponseEntity<ApiResponse<AiRecommendationRunResponse>> getRecommendation(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID runId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getRecommendation(currentUser.id(), runId)));
    }

    @GetMapping("/businesses")
    public ResponseEntity<ApiResponse<JsonNode>> listBusinesses(
            @RequestParam(required = false) String category,
            @RequestParam(required = false) String mode,
            @RequestParam(required = false) String evidenceQuality,
            @RequestParam(required = false) String q
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.listBusinesses(category, mode, evidenceQuality, q)));
    }

    @PostMapping("/businesses/compare")
    public ResponseEntity<ApiResponse<JsonNode>> compareBusinesses(
            @Valid @RequestBody CompareBusinessesRequest request
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.compareBusinesses(request)));
    }

    // -------------------------------------------------------------------------
    // Financial Feasibility, Startup Cost, Break-Even & What-If Simulations
    // -------------------------------------------------------------------------

    @PostMapping("/financial/scenarios")
    public ResponseEntity<ApiResponse<AiFinancialSimulationResponse>> computeFinancialScenarios(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestHeader(value = "X-Request-Key", required = false) UUID headerRequestKey,
            @Valid @RequestBody FinancialScenariosRequest request
    ) {
        AiFinancialSimulationResponse saved = service.computeFinancialScenarios(
                currentUser.id(), request, headerRequestKey
        );
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(saved, "Simulated financial scenarios computed and saved successfully"));
    }

    @PostMapping("/financial/what-if")
    public ResponseEntity<ApiResponse<AiFinancialSimulationResponse>> runFinancialWhatIf(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestHeader(value = "X-Request-Key", required = false) UUID headerRequestKey,
            @Valid @RequestBody FinancialWhatIfRequest request
    ) {
        AiFinancialSimulationResponse saved = service.runFinancialWhatIf(
                currentUser.id(), request, headerRequestKey
        );
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(saved, "Simulated financial what-if computed and saved successfully"));
    }

    @GetMapping("/financial/simulations")
    public ResponseEntity<ApiResponse<List<AiFinancialSimulationResponse>>> listFinancialSimulations(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestParam(required = false) UUID projectId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.listFinancialSimulations(currentUser.id(), projectId)));
    }

    @GetMapping("/financial/simulations/{simulationId}")
    public ResponseEntity<ApiResponse<AiFinancialSimulationResponse>> getFinancialSimulation(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID simulationId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getFinancialSimulation(currentUser.id(), simulationId)));
    }

    // -------------------------------------------------------------------------
    // Risk Assessments
    // -------------------------------------------------------------------------

    @PostMapping("/risk/assess")
    public ResponseEntity<ApiResponse<AiRiskAssessmentResponse>> assessRisk(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @Valid @RequestBody RiskAssessRequest request
    ) {
        AiRiskAssessmentResponse saved = service.assessRisk(currentUser.id(), request);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(saved, "Risk assessment completed and saved successfully"));
    }

    @GetMapping("/risk/assessments")
    public ResponseEntity<ApiResponse<List<AiRiskAssessmentResponse>>> listRiskAssessments(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @RequestParam(required = false) UUID projectId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.listRiskAssessments(currentUser.id(), projectId)));
    }

    @GetMapping("/risk/assessments/{assessmentId}")
    public ResponseEntity<ApiResponse<AiRiskAssessmentResponse>> getRiskAssessment(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID assessmentId
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.getRiskAssessment(currentUser.id(), assessmentId)));
    }

    // -------------------------------------------------------------------------
    // Consumer Application Feedback (Strictly Separate from V7.7 Human Eval)
    // -------------------------------------------------------------------------

    @PostMapping("/feedback")
    public ResponseEntity<ApiResponse<AiUserFeedbackResponse>> submitFeedback(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @Valid @RequestBody CreateAiFeedbackRequest request
    ) {
        AiUserFeedbackResponse saved = service.submitFeedback(currentUser.id(), request);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(saved, "Feedback recorded successfully"));
    }

    @GetMapping("/feedback")
    public ResponseEntity<ApiResponse<List<AiUserFeedbackResponse>>> listFeedback(
            @AuthenticationPrincipal AuthenticatedUser currentUser
    ) {
        return ResponseEntity.ok(ApiResponse.ok(service.listFeedback(currentUser.id())));
    }
}
