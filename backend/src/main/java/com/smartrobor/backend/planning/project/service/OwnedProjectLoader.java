package com.smartrobor.backend.planning.project.service;

import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.project.model.BusinessProject;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import java.util.UUID;

/**
 * Centralizes owner-scoped BusinessProject loading and PostgreSQL FOR UPDATE row locking
 * so all project and idea mutation paths enforce identical ownership and lock-ordering rules.
 */
public final class OwnedProjectLoader {

    private OwnedProjectLoader() {
    }

    /**
     * Loads a project for read-only access and enforces strict owner-only isolation.
     */
    public static BusinessProject loadOwnedProject(
            BusinessProjectRepository projectRepository,
            UUID entrepreneurId,
            UUID projectId
    ) {
        BusinessProject project = projectRepository.findById(projectId)
                .orElseThrow(() -> new ResourceNotFoundException("Business project not found"));

        if (!project.getEntrepreneurId().equals(entrepreneurId)) {
            throw new ForbiddenException("You do not have access to this business project");
        }
        return project;
    }

    /**
     * Acquires an owner-scoped PostgreSQL FOR UPDATE lock BEFORE loading the JPA entity so:
     * 1) Non-owners fail fast with 403 without waiting on another owner's active row lock (M3).
     * 2) Hibernate reads the latest committed row visible after lock acquisition rather than a stale
     *    pre-lock snapshot that could clobber selected_idea_id or status during concurrent PATCH (H1).
     */
    public static BusinessProject loadOwnedProjectForUpdate(
            BusinessProjectRepository projectRepository,
            UUID entrepreneurId,
            UUID projectId
    ) {
        if (!projectRepository.lockOwnedProjectRowForUpdate(projectId, entrepreneurId)) {
            if (projectRepository.existsById(projectId)) {
                throw new ForbiddenException("You do not have access to this business project");
            }
            throw new ResourceNotFoundException("Business project not found");
        }
        return loadOwnedProject(projectRepository, entrepreneurId, projectId);
    }
}
