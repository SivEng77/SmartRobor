package com.smartrobor.backend.planning.project.service;

import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.planning.project.dto.CreateProjectRequest;
import com.smartrobor.backend.planning.project.dto.UpdateProjectRequest;
import com.smartrobor.backend.planning.project.model.BusinessProject;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.repository.ProjectCoordinatesProjection;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class BusinessProjectService {

    // Matches numeric(14,2) maximum value (12 integer digits + 2 decimal places).
    private static final BigDecimal MAX_BUDGET_AMOUNT = new BigDecimal("999999999999.99");

    private final BusinessProjectRepository projectRepository;

    public BusinessProjectService(BusinessProjectRepository projectRepository) {
        this.projectRepository = projectRepository;
    }

    @Transactional
    public BusinessProjectResponse createProject(UUID entrepreneurId, CreateProjectRequest request) {
        if (request.entryMode() == null) {
            throw new BadRequestException("Entry mode is required (NEW or EXISTING)");
        }
        String trimmedTitle = requireNonBlank(request.title(), "Project title is required");
        String trimmedProvince = requireNonBlank(request.province(), "Province is required");
        validateBudgetAmount(request.budgetAmount());
        validateCoordinates(request.latitude(), request.longitude());

        ProjectStatus initialStatus = resolveInitialStatus(request.entryMode(), request.status());
        validateStatusAndOpenedOn(initialStatus, request.openedOn());

        BusinessProject project = new BusinessProject();
        // Always bind ownership to the authenticated entrepreneur, never a client-supplied user ID.
        project.setEntrepreneurId(entrepreneurId);
        project.setTitle(trimmedTitle);
        project.setEntryMode(request.entryMode());
        project.setProvince(trimmedProvince);
        project.setBudgetAmount(request.budgetAmount());
        project.setCurrency("USD");
        project.setSkills(trimToNull(request.skills()));
        project.setGoals(trimToNull(request.goals()));
        project.setStatus(initialStatus);
        project.setOpenedOn(request.openedOn());

        BusinessProject saved = projectRepository.saveAndFlush(project);

        Double latitude = null;
        Double longitude = null;
        if (request.latitude() != null && request.longitude() != null) {
            projectRepository.updateLocationPoint(saved.getId(), request.latitude(), request.longitude());
            latitude = request.latitude();
            longitude = request.longitude();
        }

        return BusinessProjectResponse.from(saved, latitude, longitude);
    }

    @Transactional(readOnly = true)
    public List<BusinessProjectResponse> listMyProjects(UUID entrepreneurId) {
        List<BusinessProject> projects = projectRepository.findAllByEntrepreneurIdOrderByCreatedAtDesc(entrepreneurId);
        // Fetch all PostGIS points for this owner in a single query to avoid N+1 database calls.
        Map<UUID, ProjectCoordinatesProjection> coordinatesById = projectRepository
                .findCoordinatesByEntrepreneurId(entrepreneurId)
                .stream()
                .collect(Collectors.toMap(ProjectCoordinatesProjection::getId, Function.identity()));

        return projects.stream()
                .map(project -> {
                    ProjectCoordinatesProjection coords = coordinatesById.get(project.getId());
                    return BusinessProjectResponse.from(
                            project,
                            coords != null ? coords.getLatitude() : null,
                            coords != null ? coords.getLongitude() : null
                    );
                })
                .toList();
    }

    @Transactional(readOnly = true)
    public BusinessProjectResponse getMyProject(UUID entrepreneurId, UUID projectId) {
        BusinessProject project = loadOwnedProject(entrepreneurId, projectId);
        ProjectCoordinatesProjection coords = projectRepository.findCoordinatesByProjectId(projectId).orElse(null);
        return BusinessProjectResponse.from(
                project,
                coords != null ? coords.getLatitude() : null,
                coords != null ? coords.getLongitude() : null
        );
    }

    @Transactional
    public BusinessProjectResponse updateMyProject(
            UUID entrepreneurId,
            UUID projectId,
            UpdateProjectRequest request
    ) {
        BusinessProject project = loadOwnedProject(entrepreneurId, projectId);

        if (Boolean.TRUE.equals(request.clearLocation())
                && (request.latitude() != null || request.longitude() != null)) {
            throw new BadRequestException("Cannot set coordinates and clearLocation=true in the same request");
        }
        validateCoordinates(request.latitude(), request.longitude());
        validateBudgetAmount(request.budgetAmount());

        if (request.title() != null) {
            String trimmedTitle = request.title().trim();
            if (trimmedTitle.isEmpty()) {
                throw new BadRequestException("Project title cannot be blank");
            }
            project.setTitle(trimmedTitle);
        }

        if (request.province() != null) {
            String trimmedProvince = request.province().trim();
            if (trimmedProvince.isEmpty()) {
                throw new BadRequestException("Province cannot be blank");
            }
            project.setProvince(trimmedProvince);
        }

        if (request.budgetAmount() != null) {
            project.setBudgetAmount(request.budgetAmount());
        }
        if (request.skills() != null) {
            project.setSkills(trimToNull(request.skills()));
        }
        if (request.goals() != null) {
            project.setGoals(trimToNull(request.goals()));
        }
        if (request.openedOn() != null) {
            project.setOpenedOn(request.openedOn());
        }

        ProjectStatus targetStatus = request.status() != null ? request.status() : project.getStatus();
        validateStatusAndOpenedOn(targetStatus, project.getOpenedOn());
        project.setStatus(targetStatus);

        BusinessProject saved = projectRepository.saveAndFlush(project);

        Double latitude;
        Double longitude;
        if (Boolean.TRUE.equals(request.clearLocation())) {
            projectRepository.clearLocationPoint(saved.getId());
            latitude = null;
            longitude = null;
        } else if (request.latitude() != null && request.longitude() != null) {
            projectRepository.updateLocationPoint(saved.getId(), request.latitude(), request.longitude());
            latitude = request.latitude();
            longitude = request.longitude();
        } else {
            ProjectCoordinatesProjection coords = projectRepository.findCoordinatesByProjectId(saved.getId()).orElse(null);
            latitude = coords != null ? coords.getLatitude() : null;
            longitude = coords != null ? coords.getLongitude() : null;
        }

        return BusinessProjectResponse.from(saved, latitude, longitude);
    }

    @Transactional
    public void deleteMyProject(UUID entrepreneurId, UUID projectId) {
        // Lock the project row (SELECT ... FOR UPDATE) before inspecting dependent records so a
        // concurrent financial_entries/report insert (which takes a PostgreSQL FOR KEY SHARE FK lock)
        // cannot race between the check and DELETE and be silently wiped by ON DELETE CASCADE.
        BusinessProject project = loadOwnedProjectForUpdate(entrepreneurId, projectId);

        // Guard against destructive cascade deletion of financial history, reports, scenarios, quotes, or tasks.
        if (projectRepository.hasProtectedDependentRecords(projectId)) {
            throw new ConflictException(
                    "Cannot delete business project while dependent financial, report, scenario, quotation, or task records exist"
            );
        }

        try {
            projectRepository.delete(project);
            // Flush inside this transaction so any DB-level RESTRICT constraint converts cleanly to 409 Conflict.
            projectRepository.flush();
        } catch (DataIntegrityViolationException ex) {
            throw new ConflictException("Cannot delete business project because it is referenced by related records");
        }
    }

    /**
     * Enforces strict owner-only access on every read and write of a business project.
     */
    private BusinessProject loadOwnedProject(UUID entrepreneurId, UUID projectId) {
        BusinessProject project = projectRepository.findById(projectId)
                .orElseThrow(() -> new ResourceNotFoundException("Business project not found"));

        if (!project.getEntrepreneurId().equals(entrepreneurId)) {
            throw new ForbiddenException("You do not have access to this business project");
        }
        return project;
    }

    private BusinessProject loadOwnedProjectForUpdate(UUID entrepreneurId, UUID projectId) {
        if (!projectRepository.lockProjectRowForUpdate(projectId)) {
            throw new ResourceNotFoundException("Business project not found");
        }
        return loadOwnedProject(entrepreneurId, projectId);
    }

    private ProjectStatus resolveInitialStatus(EntryMode entryMode, ProjectStatus requestedStatus) {
        if (requestedStatus != null) {
            return requestedStatus;
        }
        // Existing businesses can skip idea generation and begin recording monthly results immediately (Test Case 01).
        return entryMode == EntryMode.EXISTING ? ProjectStatus.OPERATING : ProjectStatus.DRAFT;
    }

    private void validateStatusAndOpenedOn(ProjectStatus status, LocalDate openedOn) {
        if (status == ProjectStatus.OPERATING && openedOn == null) {
            throw new BadRequestException("openedOn date is required when project status is OPERATING");
        }
    }

    private void validateBudgetAmount(BigDecimal budgetAmount) {
        if (budgetAmount == null) {
            return;
        }
        if (budgetAmount.compareTo(BigDecimal.ZERO) < 0) {
            throw new BadRequestException("Budget amount must be non-negative");
        }
        if (budgetAmount.stripTrailingZeros().scale() > 2 || budgetAmount.compareTo(MAX_BUDGET_AMOUNT) > 0) {
            throw new BadRequestException("Budget amount supports up to 12 integer digits and 2 decimals");
        }
    }

    private void validateCoordinates(Double latitude, Double longitude) {
        if ((latitude == null) != (longitude == null)) {
            throw new BadRequestException("Both latitude and longitude must be provided together");
        }
        if (latitude == null) {
            return;
        }
        if (!Double.isFinite(latitude) || latitude < -90.0 || latitude > 90.0) {
            throw new BadRequestException("Latitude must be between -90 and 90");
        }
        if (!Double.isFinite(longitude) || longitude < -180.0 || longitude > 180.0) {
            throw new BadRequestException("Longitude must be between -180 and 180");
        }
    }

    private String requireNonBlank(String value, String message) {
        if (value == null || value.trim().isEmpty()) {
            throw new BadRequestException(message);
        }
        return value.trim();
    }

    private String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }
}
