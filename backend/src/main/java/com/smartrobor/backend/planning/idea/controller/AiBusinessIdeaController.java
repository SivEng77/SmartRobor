package com.smartrobor.backend.planning.idea.controller;

import java.util.List;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.smartrobor.backend.common.api.ApiResponse;
import com.smartrobor.backend.planning.idea.dto.BusinessIdeaResponse;
import com.smartrobor.backend.planning.idea.dto.CreateBusinessIdeaRequest;
import com.smartrobor.backend.planning.idea.dto.CreateBusinessIdeasBatchRequest;
import com.smartrobor.backend.planning.idea.dto.GenerateBusinessIdeasRequest;
import com.smartrobor.backend.planning.idea.dto.GenerateBusinessIdeasResponse;
import com.smartrobor.backend.planning.idea.dto.SelectBusinessIdeaRequest;
import com.smartrobor.backend.planning.idea.service.AiBusinessIdeaService;
import com.smartrobor.backend.planning.idea.service.AiIdeaGenerationService;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.security.AuthenticatedUser;

import jakarta.validation.Valid;

/**
 * SP1-05 (Feature 01): Owner-isolated AI business idea storage, comparison, and
 * selection.
 * Existing businesses may skip these endpoints entirely and keep selectedIdeaId
 * null.
 * FR-01: Allows ENTREPRENEUR and PROVIDER accounts to access only their own
 * projects via OwnedProjectLoader; ADMIN remains excluded.
 */
@RestController
@RequestMapping("/api/v1/projects/{projectId}")
@PreAuthorize("hasAnyRole('ENTREPRENEUR', 'PROVIDER')")
public class AiBusinessIdeaController {

        private final AiBusinessIdeaService ideaService;
        private final AiIdeaGenerationService ideaGenerationService;

        public AiBusinessIdeaController(
                        AiBusinessIdeaService ideaService,
                        AiIdeaGenerationService ideaGenerationService) {
                this.ideaService = ideaService;
                this.ideaGenerationService = ideaGenerationService;
        }

        @PostMapping("/ideas/generate")
        public ResponseEntity<ApiResponse<GenerateBusinessIdeasResponse>> generateIdeas(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId,
                        @RequestBody(required = false) @Valid GenerateBusinessIdeasRequest request) {
                GenerateBusinessIdeasResponse generated = ideaGenerationService.generateAndSaveIdeas(
                                currentUser.id(),
                                projectId,
                                request);
                // Return 201 when new AI ideas were persisted, or 200 when FastAPI returned
                // empty-result guidance cleanly.
                HttpStatus status = generated.ideas().isEmpty() ? HttpStatus.OK : HttpStatus.CREATED;
                String message = generated.ideas().isEmpty()
                                ? "No eligible business ideas matched the current project constraints"
                                : "AI business ideas generated and saved successfully";
                return ResponseEntity.status(status).body(ApiResponse.ok(generated, message));
        }

        @PostMapping("/ideas")
        public ResponseEntity<ApiResponse<BusinessIdeaResponse>> createIdea(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId,
                        @Valid @RequestBody CreateBusinessIdeaRequest request) {
                BusinessIdeaResponse created = ideaService.createIdea(currentUser.id(), projectId, request);
                return ResponseEntity.status(HttpStatus.CREATED)
                                .body(ApiResponse.ok(created, "Business idea saved successfully"));
        }

        @PostMapping("/ideas/batch")
        public ResponseEntity<ApiResponse<List<BusinessIdeaResponse>>> createIdeasBatch(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId,
                        @Valid @RequestBody CreateBusinessIdeasBatchRequest request) {
                List<BusinessIdeaResponse> created = ideaService.createIdeasBatch(currentUser.id(), projectId, request);
                return ResponseEntity.status(HttpStatus.CREATED)
                                .body(ApiResponse.ok(created, "Business ideas saved successfully"));
        }

        @GetMapping("/ideas")
        public ResponseEntity<ApiResponse<List<BusinessIdeaResponse>>> listProjectIdeas(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId) {
                List<BusinessIdeaResponse> ideas = ideaService.listProjectIdeas(currentUser.id(), projectId);
                return ResponseEntity.ok(ApiResponse.ok(ideas));
        }

        @GetMapping("/ideas/{ideaId}")
        public ResponseEntity<ApiResponse<BusinessIdeaResponse>> getProjectIdea(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId,
                        @PathVariable UUID ideaId) {
                BusinessIdeaResponse idea = ideaService.getProjectIdea(currentUser.id(), projectId, ideaId);
                return ResponseEntity.ok(ApiResponse.ok(idea));
        }

        @DeleteMapping("/ideas/{ideaId}")
        public ResponseEntity<ApiResponse<Void>> deleteIdea(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId,
                        @PathVariable UUID ideaId) {
                ideaService.deleteIdea(currentUser.id(), projectId, ideaId);
                return ResponseEntity.ok(ApiResponse.ok(null, "Business idea deleted successfully"));
        }

        @PutMapping("/selected-idea")
        public ResponseEntity<ApiResponse<BusinessProjectResponse>> selectIdea(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId,
                        @Valid @RequestBody SelectBusinessIdeaRequest request) {
                BusinessProjectResponse updated = ideaService.selectIdea(currentUser.id(), projectId, request.ideaId());
                return ResponseEntity.ok(ApiResponse.ok(updated, "Selected business idea saved successfully"));
        }

        @DeleteMapping("/selected-idea")
        public ResponseEntity<ApiResponse<BusinessProjectResponse>> clearSelectedIdea(
                        @AuthenticationPrincipal AuthenticatedUser currentUser,
                        @PathVariable UUID projectId) {
                BusinessProjectResponse updated = ideaService.clearSelectedIdea(currentUser.id(), projectId);
                return ResponseEntity.ok(ApiResponse.ok(updated, "Selected business idea cleared successfully"));
        }
}
