package com.smartrobor.backend.planning.project.controller;

import com.smartrobor.backend.common.api.ApiResponse;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.planning.project.dto.CreateProjectRequest;
import com.smartrobor.backend.planning.project.dto.UpdateProjectRequest;
import com.smartrobor.backend.planning.project.service.BusinessProjectService;
import com.smartrobor.backend.security.AuthenticatedUser;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Feature 01 (Planning & Monitoring): Business project onboarding and owner-isolated CRUD.
 * FR-01: ENTREPRENEUR and PROVIDER (dual-role supplier-enabled owner) accounts may manage their
 * own private projects under one sign-in. OwnedProjectLoader enforces strict per-project owner
 * isolation; ADMIN remains separated from owner project endpoints.
 */
@RestController
@RequestMapping("/api/v1/projects")
@PreAuthorize("hasAnyRole('ENTREPRENEUR', 'PROVIDER')")
public class BusinessProjectController {

    private final BusinessProjectService projectService;

    public BusinessProjectController(BusinessProjectService projectService) {
        this.projectService = projectService;
    }

    @PostMapping
    public ResponseEntity<ApiResponse<BusinessProjectResponse>> createProject(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @Valid @RequestBody CreateProjectRequest request
    ) {
        BusinessProjectResponse created = projectService.createProject(currentUser.id(), request);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(created, "Business project created successfully"));
    }

    @GetMapping
    public ResponseEntity<ApiResponse<List<BusinessProjectResponse>>> listMyProjects(
            @AuthenticationPrincipal AuthenticatedUser currentUser
    ) {
        List<BusinessProjectResponse> projects = projectService.listMyProjects(currentUser.id());
        return ResponseEntity.ok(ApiResponse.ok(projects));
    }

    @GetMapping("/{projectId}")
    public ResponseEntity<ApiResponse<BusinessProjectResponse>> getMyProject(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID projectId
    ) {
        BusinessProjectResponse project = projectService.getMyProject(currentUser.id(), projectId);
        return ResponseEntity.ok(ApiResponse.ok(project));
    }

    @PatchMapping("/{projectId}")
    public ResponseEntity<ApiResponse<BusinessProjectResponse>> updateMyProject(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID projectId,
            @Valid @RequestBody UpdateProjectRequest request
    ) {
        BusinessProjectResponse updated = projectService.updateMyProject(currentUser.id(), projectId, request);
        return ResponseEntity.ok(ApiResponse.ok(updated, "Business project updated successfully"));
    }

    @DeleteMapping("/{projectId}")
    public ResponseEntity<ApiResponse<Void>> deleteMyProject(
            @AuthenticationPrincipal AuthenticatedUser currentUser,
            @PathVariable UUID projectId
    ) {
        projectService.deleteMyProject(currentUser.id(), projectId);
        return ResponseEntity.ok(ApiResponse.ok(null, "Business project deleted successfully"));
    }
}
