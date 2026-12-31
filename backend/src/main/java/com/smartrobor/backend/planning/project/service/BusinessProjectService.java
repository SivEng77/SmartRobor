package com.smartrobor.backend.planning.project.service;

import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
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
import java.util.LinkedHashMap;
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
        if (request == null) {
            throw new BadRequestException("Project request body is required");
        }

        // Mirror DTO validation rules at the service boundary so non-MVC callers cannot bypass FST-06 WBS 1.2.2.
        Map<String, String> fieldErrors = new LinkedHashMap<>();
        if (request.entryMode() == null) {
            fieldErrors.put("entryMode", "Entry mode is required (NEW or EXISTING)");
        }
        String trimmedTitle = validateRequiredText(request.title(), "title", "Project title is required", 200, "Title must not exceed 200 characters", fieldErrors);
        String trimmedProvince = validateRequiredText(request.province(), "province", "Province is required", 100, "Province must not exceed 100 characters", fieldErrors);

        String normalizedSkills = null;
        String normalizedGoals = null;
        if (request.entryMode() == EntryMode.NEW) {
            // FST-06 WBS 1.2.2: New businesses must supply capital (0 allowed), skills, and goals on creation.
            if (request.budgetAmount() == null) {
                fieldErrors.put("budgetAmount", "Budget amount is required for new business projects");
            }
            normalizedSkills = validateRequiredText(request.skills(), "skills", "Skills are required for new business projects", null, null, fieldErrors);
            normalizedGoals = validateRequiredText(request.goals(), "goals", "Goals are required for new business projects", null, null, fieldErrors);
        } else {
            // Existing businesses may omit optional planning inputs, but explicitly supplied strings cannot be blank.
            normalizedSkills = validateOptionalNonBlank(request.skills(), "skills", "Skills cannot be blank", fieldErrors);
            normalizedGoals = validateOptionalNonBlank(request.goals(), "goals", "Goals cannot be blank", fieldErrors);
        }

        validateBudgetAmount(request.budgetAmount(), fieldErrors);
        validateCoordinates(request.latitude(), request.longitude(), fieldErrors);

        ProjectStatus initialStatus = null;
        if (request.entryMode() != null) {
            initialStatus = resolveInitialStatus(request.entryMode(), request.status());
            validateStatusAndOpenedOn(initialStatus, request.openedOn(), fieldErrors);
        }

        if (!fieldErrors.isEmpty()) {
            throw new BadRequestException("Validation failed", fieldErrors);
        }

        BusinessProject project = new BusinessProject();
        // Always bind ownership to the authenticated user, never a client-supplied user ID.
        project.setEntrepreneurId(entrepreneurId);
        project.setTitle(trimmedTitle);
        project.setEntryMode(request.entryMode());
        project.setProvince(trimmedProvince);
        project.setBudgetAmount(request.budgetAmount());
        project.setCurrency("USD");
        project.setSkills(normalizedSkills);
        project.setGoals(normalizedGoals);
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
        BusinessProject project = OwnedProjectLoader.loadOwnedProject(projectRepository, entrepreneurId, projectId);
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
        // Lock the caller-owned project row BEFORE loading the JPA entity so a concurrent PATCH
        // serializes with selectIdea()/clearSelectedIdea()/other PATCHes and never flushes stale
        // selected_idea_id or status values over a committed idea selection.
        BusinessProject project = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository, entrepreneurId, projectId
        );

        if (request == null) {
            throw new BadRequestException("Project update request body is required");
        }

        Map<String, String> fieldErrors = new LinkedHashMap<>();
        if (Boolean.TRUE.equals(request.clearLocation())
                && (request.latitude() != null || request.longitude() != null)) {
            fieldErrors.put("clearLocation", "Cannot set coordinates and clearLocation=true in the same request");
        }
        validateCoordinates(request.latitude(), request.longitude(), fieldErrors);
        validateBudgetAmount(request.budgetAmount(), fieldErrors);

        String updatedTitle = null;
        if (request.title() != null) {
            updatedTitle = validateRequiredText(request.title(), "title", "Project title cannot be blank", 200, "Title must not exceed 200 characters", fieldErrors);
        }

        String updatedProvince = null;
        if (request.province() != null) {
            updatedProvince = validateRequiredText(request.province(), "province", "Province cannot be blank", 100, "Province must not exceed 100 characters", fieldErrors);
        }

        // Reject blank strings on PATCH instead of silently erasing existing skills/goals to NULL.
        String updatedSkills = validateOptionalNonBlank(request.skills(), "skills", "Skills cannot be blank", fieldErrors);
        String updatedGoals = validateOptionalNonBlank(request.goals(), "goals", "Goals cannot be blank", fieldErrors);

        LocalDate targetOpenedOn = request.openedOn() != null ? request.openedOn() : project.getOpenedOn();
        ProjectStatus targetStatus = request.status() != null ? request.status() : project.getStatus();
        validateStatusAndOpenedOn(targetStatus, targetOpenedOn, fieldErrors);

        if (!fieldErrors.isEmpty()) {
            throw new BadRequestException("Validation failed", fieldErrors);
        }

        if (updatedTitle != null) {
            project.setTitle(updatedTitle);
        }
        if (updatedProvince != null) {
            project.setProvince(updatedProvince);
        }
        if (request.budgetAmount() != null) {
            project.setBudgetAmount(request.budgetAmount());
        }
        if (updatedSkills != null) {
            project.setSkills(updatedSkills);
        }
        if (updatedGoals != null) {
            project.setGoals(updatedGoals);
        }
        if (request.openedOn() != null) {
            project.setOpenedOn(request.openedOn());
        }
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
        // Lock only caller-owned project rows (WHERE id = ? AND entrepreneur_id = ? FOR UPDATE)
        // before inspecting dependent records so a non-owner fails immediately with 403 without
        // waiting on the owner's lock, while concurrent child FK inserts still serialize cleanly.
        BusinessProject project = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository, entrepreneurId, projectId
        );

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

    private ProjectStatus resolveInitialStatus(EntryMode entryMode, ProjectStatus requestedStatus) {
        if (requestedStatus != null) {
            return requestedStatus;
        }
        // Existing businesses can skip idea generation and begin recording monthly results immediately (Test Case 01).
        return entryMode == EntryMode.EXISTING ? ProjectStatus.OPERATING : ProjectStatus.DRAFT;
    }

    private void validateStatusAndOpenedOn(ProjectStatus status, LocalDate openedOn, Map<String, String> fieldErrors) {
        if (status == ProjectStatus.OPERATING && openedOn == null) {
            fieldErrors.put("openedOn", "openedOn date is required when project status is OPERATING");
        }
    }

    private void validateBudgetAmount(BigDecimal budgetAmount, Map<String, String> fieldErrors) {
        if (budgetAmount == null) {
            return;
        }
        // Zero capital is allowed; only negative values and out-of-precision numbers are rejected.
        if (budgetAmount.compareTo(BigDecimal.ZERO) < 0) {
            fieldErrors.put("budgetAmount", "Budget amount must be non-negative");
        } else if (budgetAmount.stripTrailingZeros().scale() > 2 || budgetAmount.compareTo(MAX_BUDGET_AMOUNT) > 0) {
            fieldErrors.put("budgetAmount", "Budget amount supports up to 12 integer digits and 2 decimals");
        }
    }

    private void validateCoordinates(Double latitude, Double longitude, Map<String, String> fieldErrors) {
        if (latitude != null && longitude == null) {
            fieldErrors.put("longitude", "Longitude is required when latitude is provided");
        } else if (longitude != null && latitude == null) {
            fieldErrors.put("latitude", "Latitude is required when longitude is provided");
        }
        if (latitude != null && (!Double.isFinite(latitude) || latitude < -90.0 || latitude > 90.0)) {
            fieldErrors.put("latitude", "Latitude must be between -90 and 90");
        }
        if (longitude != null && (!Double.isFinite(longitude) || longitude < -180.0 || longitude > 180.0)) {
            fieldErrors.put("longitude", "Longitude must be between -180 and 180");
        }
    }

    private String validateRequiredText(
            String value,
            String field,
            String requiredMessage,
            Integer maxLength,
            String maxLengthMessage,
            Map<String, String> fieldErrors
    ) {
        // Use isBlank() and strip() to match DTO validators on Unicode whitespace (e.g., U+2003 EM SPACE).
        if (value == null || value.isBlank()) {
            fieldErrors.put(field, requiredMessage);
            return null;
        }
        String stripped = value.strip();
        if (maxLength != null && stripped.length() > maxLength) {
            fieldErrors.put(field, maxLengthMessage);
        }
        return stripped;
    }

    private String validateOptionalNonBlank(
            String value,
            String field,
            String blankMessage,
            Map<String, String> fieldErrors
    ) {
        if (value == null) {
            return null;
        }
        if (value.isBlank()) {
            fieldErrors.put(field, blankMessage);
            return null;
        }
        return value.strip();
    }
}
