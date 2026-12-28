package com.smartrobor.backend.planning.idea.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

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
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.repository.ProjectCoordinatesProjection;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

@ExtendWith(MockitoExtension.class)
class AiBusinessIdeaServiceTest {

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Mock
    private BusinessProjectRepository projectRepository;

    @Mock
    private AiBusinessIdeaRepository ideaRepository;

    private AiBusinessIdeaService ideaService;

    @BeforeEach
    void setUp() {
        ideaService = new AiBusinessIdeaService(projectRepository, ideaRepository);
    }

    @Test
    void createsIdeaWithStructuredRisksAndNormalizesJsonNullToSqlNull() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);

        JsonNode assumptions = objectMapper.readTree("{\"monthlyRentUsd\": 350, \"source\": \"pilot\"}");
        JsonNode risks = objectMapper.readTree("[{\"title\": \"High rent\", \"severity\": \"HIGH\"}]");
        JsonNode jsonNull = objectMapper.nullNode();

        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(ideaRepository.saveAndFlush(any(AiBusinessIdea.class))).thenAnswer(inv -> {
            AiBusinessIdea saved = inv.getArgument(0);
            saved.setId(UUID.randomUUID());
            saved.setCreatedAt(Instant.now());
            return saved;
        });

        BusinessIdeaResponse response = ideaService.createIdea(
                ownerId,
                projectId,
                new CreateBusinessIdeaRequest("  Specialty Coffee Cart  ", "  Low-capital coffee cart  ", assumptions, risks, jsonNull)
        );

        assertThat(response.projectId()).isEqualTo(projectId);
        assertThat(response.title()).isEqualTo("Specialty Coffee Cart");
        assertThat(response.summary()).isEqualTo("Low-capital coffee cart");
        assertThat(response.assumptions()).isEqualTo(assumptions);
        assertThat(response.risks()).isEqualTo(risks);
        assertThat(response.validationChecklist()).isNull();
        assertThat(response.selected()).isFalse();
    }

    @Test
    void rejectsPrimitiveJsonValueInRisksField() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));

        JsonNode invalidScalar = objectMapper.readTree("\"not-an-object-or-array\"");

        assertThatThrownBy(() -> ideaService.createIdea(
                ownerId,
                projectId,
                new CreateBusinessIdeaRequest("Coffee Cart", "Summary", null, invalidScalar, null)
        ))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("risks must be a JSON object or array");

        verify(ideaRepository, never()).saveAndFlush(any());
    }

    @Test
    void rejectsOversizedJsonField() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));

        String hugeText = "a".repeat(70_000);
        JsonNode oversized = objectMapper.readTree("{\"note\": \"" + hugeText + "\"}");

        assertThatThrownBy(() -> ideaService.createIdea(
                ownerId,
                projectId,
                new CreateBusinessIdeaRequest("Coffee Cart", "Summary", oversized, null, null)
        ))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("exceeds maximum allowed size");

        verify(ideaRepository, never()).saveAndFlush(any());
    }

    @Test
    void rejectsBatchBeforeSavingWhenAnyEntryIsInvalid() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));

        CreateBusinessIdeasBatchRequest batch = new CreateBusinessIdeasBatchRequest(List.of(
                new CreateBusinessIdeaRequest("Valid Idea", "Valid summary", null, null, null),
                new CreateBusinessIdeaRequest("   ", "Blank title", null, null, null)
        ));

        assertThatThrownBy(() -> ideaService.createIdeasBatch(ownerId, projectId, batch))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Idea title is required");

        verify(ideaRepository, never()).saveAllAndFlush(anyList());
    }

    @Test
    void listIdeasMarksOnlySelectedIdeaTrue() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        UUID idea1Id = UUID.randomUUID();
        UUID idea2Id = UUID.randomUUID();

        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.PLANNING);
        project.setSelectedIdeaId(idea1Id);

        AiBusinessIdea idea1 = buildIdea(idea1Id, projectId, "Idea 1");
        AiBusinessIdea idea2 = buildIdea(idea2Id, projectId, "Idea 2");

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(projectId)).thenReturn(List.of(idea1, idea2));

        List<BusinessIdeaResponse> result = ideaService.listProjectIdeas(ownerId, projectId);

        assertThat(result).hasSize(2);
        assertThat(result.get(0).id()).isEqualTo(idea1Id);
        assertThat(result.get(0).selected()).isTrue();
        assertThat(result.get(1).id()).isEqualTo(idea2Id);
        assertThat(result.get(1).selected()).isFalse();
    }

    @Test
    void selectIdeaAdvancesDraftProjectToPlanningAndPreservesCoordinates() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        UUID ideaId = UUID.randomUUID();

        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        AiBusinessIdea idea = buildIdea(ideaId, projectId, "Mobile Coffee Cart");

        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(ideaRepository.findById(ideaId)).thenReturn(Optional.of(idea));
        when(projectRepository.saveAndFlush(any(BusinessProject.class))).thenAnswer(inv -> inv.getArgument(0));
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.of(coords(projectId, 11.5564, 104.9282)));

        BusinessProjectResponse updated = ideaService.selectIdea(ownerId, projectId, ideaId);

        assertThat(updated.selectedIdeaId()).isEqualTo(ideaId);
        assertThat(updated.status()).isEqualTo(ProjectStatus.PLANNING);
        assertThat(updated.latitude()).isEqualTo(11.5564);
        assertThat(updated.longitude()).isEqualTo(104.9282);
    }

    @Test
    void selectIdeaKeepsOperatingStatusUnchangedForExistingBusiness() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        UUID ideaId = UUID.randomUUID();

        BusinessProject existingProject = buildProject(projectId, ownerId, EntryMode.EXISTING, ProjectStatus.OPERATING);
        existingProject.setOpenedOn(LocalDate.of(2025, 5, 1));
        AiBusinessIdea idea = buildIdea(ideaId, projectId, "Expansion Idea");

        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(existingProject));
        when(ideaRepository.findById(ideaId)).thenReturn(Optional.of(idea));
        when(projectRepository.saveAndFlush(any(BusinessProject.class))).thenAnswer(inv -> inv.getArgument(0));
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.empty());

        BusinessProjectResponse updated = ideaService.selectIdea(ownerId, projectId, ideaId);

        assertThat(updated.selectedIdeaId()).isEqualTo(ideaId);
        assertThat(updated.status()).isEqualTo(ProjectStatus.OPERATING);
    }

    @Test
    void selectIdeaRejectsIdeaFromAnotherProjectOfSameOwnerWith400() {
        UUID ownerId = UUID.randomUUID();
        UUID project1Id = UUID.randomUUID();
        UUID project2Id = UUID.randomUUID();
        UUID ideaOnProject2Id = UUID.randomUUID();

        BusinessProject project1 = buildProject(project1Id, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        BusinessProject project2 = buildProject(project2Id, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        AiBusinessIdea ideaOnProject2 = buildIdea(ideaOnProject2Id, project2Id, "Other Project Idea");

        when(projectRepository.lockOwnedProjectRowForUpdate(project1Id, ownerId)).thenReturn(true);
        when(projectRepository.findById(project1Id)).thenReturn(Optional.of(project1));
        when(ideaRepository.findById(ideaOnProject2Id)).thenReturn(Optional.of(ideaOnProject2));
        when(projectRepository.findById(project2Id)).thenReturn(Optional.of(project2));

        assertThatThrownBy(() -> ideaService.selectIdea(ownerId, project1Id, ideaOnProject2Id))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("same business project");

        verify(projectRepository, never()).saveAndFlush(any());
    }

    @Test
    void selectIdeaRejectsIdeaOwnedByAnotherEntrepreneurWith403() {
        UUID ownerAId = UUID.randomUUID();
        UUID ownerBId = UUID.randomUUID();
        UUID projectAId = UUID.randomUUID();
        UUID projectBId = UUID.randomUUID();
        UUID ideaOfOwnerBId = UUID.randomUUID();

        BusinessProject projectA = buildProject(projectAId, ownerAId, EntryMode.NEW, ProjectStatus.DRAFT);
        BusinessProject projectB = buildProject(projectBId, ownerBId, EntryMode.NEW, ProjectStatus.DRAFT);
        AiBusinessIdea ideaOfOwnerB = buildIdea(ideaOfOwnerBId, projectBId, "Owner B Idea");

        when(projectRepository.lockOwnedProjectRowForUpdate(projectAId, ownerAId)).thenReturn(true);
        when(projectRepository.findById(projectAId)).thenReturn(Optional.of(projectA));
        when(ideaRepository.findById(ideaOfOwnerBId)).thenReturn(Optional.of(ideaOfOwnerB));
        when(projectRepository.findById(projectBId)).thenReturn(Optional.of(projectB));

        assertThatThrownBy(() -> ideaService.selectIdea(ownerAId, projectAId, ideaOfOwnerBId))
                .isInstanceOf(ForbiddenException.class);

        verify(projectRepository, never()).saveAndFlush(any());
    }

    @Test
    void deleteSelectedIdeaClearsProjectSelectedIdeaIdBeforeDeleting() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        UUID ideaId = UUID.randomUUID();

        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.PLANNING);
        project.setSelectedIdeaId(ideaId);
        AiBusinessIdea idea = buildIdea(ideaId, projectId, "Selected Idea");

        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(ideaRepository.findById(ideaId)).thenReturn(Optional.of(idea));

        ideaService.deleteIdea(ownerId, projectId, ideaId);

        assertThat(project.getSelectedIdeaId()).isNull();
        verify(projectRepository).saveAndFlush(project);
        verify(ideaRepository).delete(idea);
        verify(ideaRepository).flush();
    }

    @Test
    void deleteIdeaReferencedByFinancialScenarioThrows409AndKeepsSelection() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        UUID ideaId = UUID.randomUUID();

        BusinessProject project = buildProject(projectId, ownerId, EntryMode.NEW, ProjectStatus.PLANNING);
        project.setSelectedIdeaId(ideaId);
        AiBusinessIdea idea = buildIdea(ideaId, projectId, "Scenario-Linked Idea");

        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(ideaRepository.findById(ideaId)).thenReturn(Optional.of(idea));
        when(ideaRepository.isReferencedByFinancialScenarios(ideaId)).thenReturn(true);

        assertThatThrownBy(() -> ideaService.deleteIdea(ownerId, projectId, ideaId))
                .isInstanceOf(ConflictException.class)
                .hasMessageContaining("financial scenarios");

        assertThat(project.getSelectedIdeaId()).isEqualTo(ideaId);
        verify(projectRepository, never()).saveAndFlush(any());
        verify(ideaRepository, never()).delete(any());
    }

    @Test
    void clearSelectedIdeaByNonOwnerReturns403WithoutLocking() {
        UUID intruderId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();

        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, intruderId)).thenReturn(false);
        when(projectRepository.existsById(projectId)).thenReturn(true);

        assertThatThrownBy(() -> ideaService.clearSelectedIdea(intruderId, projectId))
                .isInstanceOf(ForbiddenException.class);

        verify(projectRepository, never()).lockProjectRowForUpdate(any());
        verify(projectRepository, never()).saveAndFlush(any());
    }

    @Test
    void clearSelectedIdeaOnMissingProjectReturns404() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();

        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(false);
        when(projectRepository.existsById(projectId)).thenReturn(false);

        assertThatThrownBy(() -> ideaService.clearSelectedIdea(ownerId, projectId))
                .isInstanceOf(ResourceNotFoundException.class);
    }

    @Test
    void getIdeaRejectsCrossProjectLookupForSameOwnerWith404() {
        UUID ownerId = UUID.randomUUID();
        UUID project1Id = UUID.randomUUID();
        UUID project2Id = UUID.randomUUID();
        UUID idea2Id = UUID.randomUUID();

        BusinessProject project1 = buildProject(project1Id, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        BusinessProject project2 = buildProject(project2Id, ownerId, EntryMode.NEW, ProjectStatus.DRAFT);
        AiBusinessIdea idea2 = buildIdea(idea2Id, project2Id, "Project 2 Idea");

        when(projectRepository.findById(project1Id)).thenReturn(Optional.of(project1));
        when(ideaRepository.findById(idea2Id)).thenReturn(Optional.of(idea2));
        when(projectRepository.findById(project2Id)).thenReturn(Optional.of(project2));

        assertThatThrownBy(() -> ideaService.getProjectIdea(ownerId, project1Id, idea2Id))
                .isInstanceOf(ResourceNotFoundException.class)
                .hasMessageContaining("not found in this business project");
    }

    private BusinessProject buildProject(UUID projectId, UUID ownerId, EntryMode entryMode, ProjectStatus status) {
        BusinessProject project = new BusinessProject();
        project.setId(projectId);
        project.setEntrepreneurId(ownerId);
        project.setTitle("Smart Coffee");
        project.setProvince("Phnom Penh");
        project.setBudgetAmount(new BigDecimal("2500.00"));
        project.setCurrency("USD");
        project.setEntryMode(entryMode);
        project.setStatus(status);
        project.setCreatedAt(Instant.now());
        return project;
    }

    private AiBusinessIdea buildIdea(UUID ideaId, UUID projectId, String title) {
        AiBusinessIdea idea = new AiBusinessIdea();
        idea.setId(ideaId);
        idea.setProjectId(projectId);
        idea.setTitle(title);
        idea.setSummary("Summary for " + title);
        idea.setCreatedAt(Instant.now());
        return idea;
    }

    private ProjectCoordinatesProjection coords(UUID projectId, double lat, double lon) {
        return new ProjectCoordinatesProjection() {
            @Override
            public UUID getId() {
                return projectId;
            }

            @Override
            public Double getLatitude() {
                return lat;
            }

            @Override
            public Double getLongitude() {
                return lon;
            }
        };
    }
}
