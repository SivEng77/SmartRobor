package com.smartrobor.backend.planning.idea.service;

import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.idea.dto.BusinessIdeaResponse;
import com.smartrobor.backend.planning.idea.dto.CreateBusinessIdeaRequest;
import com.smartrobor.backend.planning.idea.dto.CreateBusinessIdeasBatchRequest;
import com.smartrobor.backend.planning.idea.model.AiBusinessIdea;
import com.smartrobor.backend.planning.idea.repository.AiBusinessIdeaRepository;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.planning.project.model.BusinessProject;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.repository.ProjectCoordinatesProjection;
import com.smartrobor.backend.planning.project.service.OwnedProjectLoader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.databind.JsonNode;

@Service
public class AiBusinessIdeaService {

    // Guardrail against oversized JSONB documents in assumptions/risks/checklist fields.
    private static final int MAX_JSON_FIELD_BYTES = 65_536;
    private static final int MAX_BATCH_SIZE = 20;

    private final BusinessProjectRepository projectRepository;
    private final AiBusinessIdeaRepository ideaRepository;

    public AiBusinessIdeaService(
            BusinessProjectRepository projectRepository,
            AiBusinessIdeaRepository ideaRepository
    ) {
        this.projectRepository = projectRepository;
        this.ideaRepository = ideaRepository;
    }

    @Transactional
    public BusinessIdeaResponse createIdea(
            UUID entrepreneurId,
            UUID projectId,
            CreateBusinessIdeaRequest request
    ) {
        // Acquire owner-scoped row lock on parent project before inserting child idea so concurrent
        // project deletion and idea selection serialize consistently with parent-before-child lock ordering.
        BusinessProject project = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository, entrepreneurId, projectId
        );
        AiBusinessIdea idea = buildIdeaEntity(project.getId(), request);
        AiBusinessIdea saved = ideaRepository.saveAndFlush(idea);
        return BusinessIdeaResponse.from(saved, project.getSelectedIdeaId());
    }

    @Transactional
    public List<BusinessIdeaResponse> createIdeasBatch(
            UUID entrepreneurId,
            UUID projectId,
            CreateBusinessIdeasBatchRequest request
    ) {
        if (request == null || request.ideas() == null || request.ideas().isEmpty()) {
            throw new BadRequestException("At least one business idea is required");
        }
        if (request.ideas().size() > MAX_BATCH_SIZE) {
            throw new BadRequestException("Cannot save more than " + MAX_BATCH_SIZE + " business ideas in one request");
        }

        BusinessProject project = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository, entrepreneurId, projectId
        );

        // Validate every item before writing so malformed input never persists a partial batch.
        List<AiBusinessIdea> entities = new ArrayList<>(request.ideas().size());
        for (CreateBusinessIdeaRequest item : request.ideas()) {
            if (item == null) {
                throw new BadRequestException("Idea entry cannot be null");
            }
            entities.add(buildIdeaEntity(project.getId(), item));
        }

        List<AiBusinessIdea> saved = ideaRepository.saveAllAndFlush(entities);
        UUID selectedIdeaId = project.getSelectedIdeaId();
        return saved.stream()
                .map(idea -> BusinessIdeaResponse.from(idea, selectedIdeaId))
                .toList();
    }

    @Transactional(readOnly = true)
    public List<BusinessIdeaResponse> listProjectIdeas(UUID entrepreneurId, UUID projectId) {
        BusinessProject project = OwnedProjectLoader.loadOwnedProject(projectRepository, entrepreneurId, projectId);
        UUID selectedIdeaId = project.getSelectedIdeaId();
        return ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(projectId).stream()
                .map(idea -> BusinessIdeaResponse.from(idea, selectedIdeaId))
                .toList();
    }

    @Transactional(readOnly = true)
    public BusinessIdeaResponse getProjectIdea(UUID entrepreneurId, UUID projectId, UUID ideaId) {
        BusinessProject project = OwnedProjectLoader.loadOwnedProject(projectRepository, entrepreneurId, projectId);
        AiBusinessIdea idea = loadProjectScopedIdea(entrepreneurId, projectId, ideaId, false);
        return BusinessIdeaResponse.from(idea, project.getSelectedIdeaId());
    }

    @Transactional
    public BusinessProjectResponse selectIdea(UUID entrepreneurId, UUID projectId, UUID ideaId) {
        if (ideaId == null) {
            throw new BadRequestException("Idea ID is required");
        }

        // Lock the caller-owned project row before loading mutable state so concurrent PATCHes,
        // selections, or deletes serialize cleanly on the parent project row.
        BusinessProject project = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository, entrepreneurId, projectId
        );
        AiBusinessIdea idea = loadProjectScopedIdea(entrepreneurId, projectId, ideaId, true);

        project.setSelectedIdeaId(idea.getId());
        // Advance newly created DRAFT projects to PLANNING once an idea is chosen; keep other statuses intact.
        if (project.getStatus() == ProjectStatus.DRAFT) {
            project.setStatus(ProjectStatus.PLANNING);
        }

        // Flush inside this transaction so PostgreSQL's fn_enforce_project_isolation() trigger verifies the link.
        BusinessProject saved = projectRepository.saveAndFlush(project);
        return toProjectResponseWithCoordinates(saved);
    }

    @Transactional
    public BusinessProjectResponse clearSelectedIdea(UUID entrepreneurId, UUID projectId) {
        BusinessProject project = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository, entrepreneurId, projectId
        );
        project.setSelectedIdeaId(null);
        BusinessProject saved = projectRepository.saveAndFlush(project);
        return toProjectResponseWithCoordinates(saved);
    }

    @Transactional
    public void deleteIdea(UUID entrepreneurId, UUID projectId, UUID ideaId) {
        BusinessProject project = OwnedProjectLoader.loadOwnedProjectForUpdate(
                projectRepository, entrepreneurId, projectId
        );
        AiBusinessIdea idea = loadProjectScopedIdea(entrepreneurId, projectId, ideaId, false);

        // Block deletion while financial scenarios reference this idea (consistent with protected project delete -> 409).
        // Holding the project FOR UPDATE lock also serializes concurrent financial_scenarios inserts (FK FOR KEY SHARE).
        if (ideaRepository.isReferencedByFinancialScenarios(idea.getId())) {
            throw new ConflictException("Cannot delete business idea while financial scenarios reference it");
        }

        // Clear selected_idea_id explicitly before deleting so JPA persistence context stays aligned with ON DELETE SET NULL.
        if (idea.getId().equals(project.getSelectedIdeaId())) {
            project.setSelectedIdeaId(null);
            projectRepository.saveAndFlush(project);
        }

        ideaRepository.delete(idea);
        ideaRepository.flush();
    }

    private AiBusinessIdea buildIdeaEntity(UUID projectId, CreateBusinessIdeaRequest request) {
        String trimmedTitle = requireNonBlank(request.title(), "Idea title is required");
        if (trimmedTitle.length() > 200) {
            throw new BadRequestException("Idea title must not exceed 200 characters");
        }
        String trimmedSummary = requireNonBlank(request.summary(), "Idea summary is required");
        if (trimmedSummary.length() > 10000) {
            throw new BadRequestException("Idea summary must not exceed 10000 characters");
        }

        AiBusinessIdea idea = new AiBusinessIdea();
        // Always bind to the verified path projectId rather than any client payload field.
        idea.setProjectId(projectId);
        idea.setTitle(trimmedTitle);
        idea.setSummary(trimmedSummary);
        idea.setAssumptionsJson(normalizeStructuredJson(request.assumptions(), "assumptions"));
        idea.setRisksJson(normalizeStructuredJson(request.risks(), "risks"));
        idea.setValidationChecklistJson(normalizeStructuredJson(request.validationChecklist(), "validationChecklist"));
        return idea;
    }

    /**
     * Enforces both cross-owner isolation (403) and same-owner cross-project isolation (Acceptance Test Case 07).
     */
    private AiBusinessIdea loadProjectScopedIdea(
            UUID entrepreneurId,
            UUID projectId,
            UUID ideaId,
            boolean rejectCrossProjectAsBadRequest
    ) {
        AiBusinessIdea idea = ideaRepository.findById(ideaId)
                .orElseThrow(() -> new ResourceNotFoundException("Business idea not found"));

        if (idea.getProjectId().equals(projectId)) {
            return idea;
        }

        boolean belongsToSameOwner = projectRepository.findById(idea.getProjectId())
                .map(otherProject -> otherProject.getEntrepreneurId().equals(entrepreneurId))
                .orElse(false);

        if (!belongsToSameOwner) {
            throw new ForbiddenException("You do not have access to this business idea");
        }

        if (rejectCrossProjectAsBadRequest) {
            throw new BadRequestException("Selected idea must belong to the same business project");
        }
        throw new ResourceNotFoundException("Business idea not found in this business project");
    }

    private BusinessProjectResponse toProjectResponseWithCoordinates(BusinessProject project) {
        ProjectCoordinatesProjection coords = projectRepository
                .findCoordinatesByProjectId(project.getId())
                .orElse(null);
        return BusinessProjectResponse.from(
                project,
                coords != null ? coords.getLatitude() : null,
                coords != null ? coords.getLongitude() : null
        );
    }

    private JsonNode normalizeStructuredJson(JsonNode node, String fieldName) {
        if (node == null || node.isNull()) {
            return null;
        }
        if (!node.isObject() && !node.isArray()) {
            throw new BadRequestException(fieldName + " must be a JSON object or array");
        }
        int utf8Bytes = node.toString().getBytes(StandardCharsets.UTF_8).length;
        if (utf8Bytes > MAX_JSON_FIELD_BYTES) {
            throw new BadRequestException(fieldName + " exceeds maximum allowed size of " + MAX_JSON_FIELD_BYTES + " bytes");
        }
        return node;
    }

    private String requireNonBlank(String value, String message) {
        if (value == null || value.trim().isEmpty()) {
            throw new BadRequestException(message);
        }
        return value.trim();
    }
}
