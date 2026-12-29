package com.smartrobor.backend.planning.project.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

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
import org.springframework.dao.DataIntegrityViolationException;

@ExtendWith(MockitoExtension.class)
class BusinessProjectServiceTest {

    @Mock
    private BusinessProjectRepository projectRepository;

    private BusinessProjectService projectService;

    @BeforeEach
    void setUp() {
        projectService = new BusinessProjectService(projectRepository);
    }

    @Test
    void createNewProjectDefaultsToDraftInUsdAndStoresCoordinates() {
        UUID ownerId = UUID.randomUUID();
        stubSaveAndFlush();

        BusinessProjectResponse response = projectService.createProject(ownerId, new CreateProjectRequest(
                "Phnom Penh Coffee Corner",
                EntryMode.NEW,
                "Phnom Penh",
                new BigDecimal("2000.00"),
                "Barista",
                "Open small specialty shop",
                null,
                null,
                11.5564,
                104.9282
        ));

        assertThat(response.status()).isEqualTo(ProjectStatus.DRAFT);
        assertThat(response.currency()).isEqualTo("USD");
        assertThat(response.entrepreneurId()).isEqualTo(ownerId);
        assertThat(response.selectedIdeaId()).isNull();
        assertThat(response.latitude()).isEqualTo(11.5564);
        assertThat(response.longitude()).isEqualTo(104.9282);
        verify(projectRepository).updateLocationPoint(response.id(), 11.5564, 104.9282);
    }

    @Test
    void createProjectWithoutCoordinatesSkipsPostgisUpdate() {
        UUID ownerId = UUID.randomUUID();
        stubSaveAndFlush();

        BusinessProjectResponse response = projectService.createProject(ownerId, new CreateProjectRequest(
                "No GPS Project",
                EntryMode.NEW,
                "Battambang",
                null,
                null,
                null,
                null,
                null,
                null,
                null
        ));

        assertThat(response.latitude()).isNull();
        assertThat(response.longitude()).isNull();
        verify(projectRepository, never()).updateLocationPoint(any(), any(Double.class), any(Double.class));
    }

    @Test
    void createExistingProjectRequiresOpenedOnDate() {
        UUID ownerId = UUID.randomUUID();

        assertThatThrownBy(() -> projectService.createProject(ownerId, new CreateProjectRequest(
                "Existing Noodle Shop",
                EntryMode.EXISTING,
                "Siem Reap",
                null,
                null,
                null,
                null,
                null,
                null,
                null
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("openedOn");
    }

    @Test
    void createExistingProjectDefaultsToOperatingWhenOpenedOnProvided() {
        UUID ownerId = UUID.randomUUID();
        LocalDate openedOn = LocalDate.of(2025, 6, 1);
        stubSaveAndFlush();

        BusinessProjectResponse response = projectService.createProject(ownerId, new CreateProjectRequest(
                "Existing Coffee Shop",
                EntryMode.EXISTING,
                "Phnom Penh",
                new BigDecimal("1500.00"),
                null,
                null,
                null,
                openedOn,
                null,
                null
        ));

        assertThat(response.entryMode()).isEqualTo(EntryMode.EXISTING);
        assertThat(response.status()).isEqualTo(ProjectStatus.OPERATING);
        assertThat(response.openedOn()).isEqualTo(openedOn);
        assertThat(response.selectedIdeaId()).isNull();
    }

    @Test
    void listAndGetMyProjectsReturnOwnedRecordsWithPostgisCoordinates() {
        UUID ownerId = UUID.randomUUID();
        BusinessProject project1 = buildProject(ownerId, "Cafe A", EntryMode.NEW, ProjectStatus.DRAFT);
        BusinessProject project2 = buildProject(ownerId, "Cafe B", EntryMode.EXISTING, ProjectStatus.OPERATING);
        project2.setOpenedOn(LocalDate.of(2025, 1, 10));

        ProjectCoordinatesProjection coords1 = projection(project1.getId(), 11.5564, 104.9282);

        when(projectRepository.findAllByEntrepreneurIdOrderByCreatedAtDesc(ownerId))
                .thenReturn(List.of(project1, project2));
        when(projectRepository.findCoordinatesByEntrepreneurId(ownerId))
                .thenReturn(List.of(coords1));
        when(projectRepository.findById(project1.getId())).thenReturn(Optional.of(project1));
        when(projectRepository.findCoordinatesByProjectId(project1.getId())).thenReturn(Optional.of(coords1));

        List<BusinessProjectResponse> listed = projectService.listMyProjects(ownerId);
        assertThat(listed).hasSize(2);
        assertThat(listed.get(0).latitude()).isEqualTo(11.5564);
        assertThat(listed.get(0).longitude()).isEqualTo(104.9282);
        assertThat(listed.get(1).latitude()).isNull();
        assertThat(listed.get(1).longitude()).isNull();

        BusinessProjectResponse single = projectService.getMyProject(ownerId, project1.getId());
        assertThat(single.id()).isEqualTo(project1.getId());
        assertThat(single.latitude()).isEqualTo(11.5564);
    }

    @Test
    void updateMyProjectPreservesOmittedFieldsAndUpdatesProvidedFields() {
        UUID ownerId = UUID.randomUUID();
        BusinessProject existing = buildProject(ownerId, "Original Cafe", EntryMode.NEW, ProjectStatus.DRAFT);
        existing.setBudgetAmount(new BigDecimal("2500.00"));
        existing.setSkills("Barista");
        existing.setGoals("Serve morning commuters");

        ProjectCoordinatesProjection existingCoords = projection(existing.getId(), 11.5564, 104.9282);
        when(projectRepository.lockOwnedProjectRowForUpdate(existing.getId(), ownerId)).thenReturn(true);
        when(projectRepository.findById(existing.getId())).thenReturn(Optional.of(existing));
        when(projectRepository.saveAndFlush(any(BusinessProject.class))).thenAnswer(inv -> inv.getArgument(0));
        when(projectRepository.findCoordinatesByProjectId(existing.getId())).thenReturn(Optional.of(existingCoords));

        // Partial PATCH updates only budget and status+openedOn; title, province, skills, goals, coordinates stay intact
        BusinessProjectResponse updated = projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                null,
                null,
                new BigDecimal("3000.50"),
                null,
                null,
                ProjectStatus.OPERATING,
                LocalDate.of(2026, 2, 1),
                null,
                null,
                null
        ));

        assertThat(updated.title()).isEqualTo("Original Cafe");
        assertThat(updated.province()).isEqualTo("Phnom Penh");
        assertThat(updated.budgetAmount()).isEqualByComparingTo("3000.50");
        assertThat(updated.skills()).isEqualTo("Barista");
        assertThat(updated.goals()).isEqualTo("Serve morning commuters");
        assertThat(updated.status()).isEqualTo(ProjectStatus.OPERATING);
        assertThat(updated.openedOn()).isEqualTo(LocalDate.of(2026, 2, 1));
        assertThat(updated.latitude()).isEqualTo(11.5564);
        assertThat(updated.longitude()).isEqualTo(104.9282);
    }

    @Test
    void updateMyProjectUpdatesAndClearsCoordinatesAndRejectsConflictingInputs() {
        UUID ownerId = UUID.randomUUID();
        BusinessProject existing = buildProject(ownerId, "Map Shop", EntryMode.NEW, ProjectStatus.DRAFT);
        when(projectRepository.lockOwnedProjectRowForUpdate(existing.getId(), ownerId)).thenReturn(true);
        when(projectRepository.findById(existing.getId())).thenReturn(Optional.of(existing));
        when(projectRepository.saveAndFlush(any(BusinessProject.class))).thenAnswer(inv -> inv.getArgument(0));

        // 1. Update coordinates to valid boundary values
        BusinessProjectResponse moved = projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                null, null, null, null, null, null, null, 90.0, -180.0, false
        ));
        assertThat(moved.latitude()).isEqualTo(90.0);
        assertThat(moved.longitude()).isEqualTo(-180.0);
        verify(projectRepository).updateLocationPoint(existing.getId(), 90.0, -180.0);

        // 2. Clear location explicitly
        BusinessProjectResponse cleared = projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                null, null, null, null, null, null, null, null, null, true
        ));
        assertThat(cleared.latitude()).isNull();
        assertThat(cleared.longitude()).isNull();
        verify(projectRepository).clearLocationPoint(existing.getId());

        // 3. Reject conflicting clearLocation=true + coordinates (both or single)
        assertThatThrownBy(() -> projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                null, null, null, null, null, null, null, 11.5, 104.9, true
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("clearLocation");

        assertThatThrownBy(() -> projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                null, null, null, null, null, null, null, null, 104.9, true
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("clearLocation");
    }

    @Test
    void rejectsInvalidBudgetBlankFieldsIncompleteCoordinatesAndOperatingWithoutOpenedOn() {
        UUID ownerId = UUID.randomUUID();
        BusinessProject existing = buildProject(ownerId, "Valid Shop", EntryMode.NEW, ProjectStatus.DRAFT);
        when(projectRepository.lockOwnedProjectRowForUpdate(existing.getId(), ownerId)).thenReturn(true);
        when(projectRepository.findById(existing.getId())).thenReturn(Optional.of(existing));

        // Negative budget
        assertThatThrownBy(() -> projectService.createProject(ownerId, new CreateProjectRequest(
                "Shop", EntryMode.NEW, "Phnom Penh", new BigDecimal("-1.00"), null, null, null, null, null, null
        ))).isInstanceOf(BadRequestException.class);

        // Exceeds numeric(14,2) decimal precision
        assertThatThrownBy(() -> projectService.createProject(ownerId, new CreateProjectRequest(
                "Shop", EntryMode.NEW, "Phnom Penh", new BigDecimal("100.123"), null, null, null, null, null, null
        ))).isInstanceOf(BadRequestException.class);

        // Only latitude without longitude
        assertThatThrownBy(() -> projectService.createProject(ownerId, new CreateProjectRequest(
                "Shop", EntryMode.NEW, "Phnom Penh", null, null, null, null, null, 11.55, null
        ))).isInstanceOf(BadRequestException.class);

        // Out-of-range latitude
        assertThatThrownBy(() -> projectService.createProject(ownerId, new CreateProjectRequest(
                "Shop", EntryMode.NEW, "Phnom Penh", null, null, null, null, null, 90.1, 104.9
        ))).isInstanceOf(BadRequestException.class);

        // Blank title on PATCH
        assertThatThrownBy(() -> projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                "   ", null, null, null, null, null, null, null, null, null
        ))).isInstanceOf(BadRequestException.class);

        // Blank province on PATCH
        assertThatThrownBy(() -> projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                null, "   ", null, null, null, null, null, null, null, null
        ))).isInstanceOf(BadRequestException.class);

        // Moving to OPERATING without openedOn
        assertThatThrownBy(() -> projectService.updateMyProject(ownerId, existing.getId(), new UpdateProjectRequest(
                null, null, null, null, null, ProjectStatus.OPERATING, null, null, null, null
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("openedOn");
    }

    @Test
    void deleteMyProjectAcquiresOwnerScopedRowLockDeletesUnreferencedProjectAndProtectsDependentRecords() {
        UUID ownerId = UUID.randomUUID();
        BusinessProject unreferenced = buildProject(ownerId, "Draft Shop", EntryMode.NEW, ProjectStatus.DRAFT);
        when(projectRepository.lockOwnedProjectRowForUpdate(unreferenced.getId(), ownerId)).thenReturn(true);
        when(projectRepository.findById(unreferenced.getId())).thenReturn(Optional.of(unreferenced));
        when(projectRepository.hasProtectedDependentRecords(unreferenced.getId())).thenReturn(false);

        projectService.deleteMyProject(ownerId, unreferenced.getId());
        verify(projectRepository).lockOwnedProjectRowForUpdate(unreferenced.getId(), ownerId);
        verify(projectRepository, never()).lockProjectRowForUpdate(any());
        verify(projectRepository).delete(unreferenced);
        verify(projectRepository).flush();

        // Project with dependent financial/report records -> 409 Conflict without calling delete
        BusinessProject protectedProject = buildProject(ownerId, "Operating Shop", EntryMode.EXISTING, ProjectStatus.OPERATING);
        when(projectRepository.lockOwnedProjectRowForUpdate(protectedProject.getId(), ownerId)).thenReturn(true);
        when(projectRepository.findById(protectedProject.getId())).thenReturn(Optional.of(protectedProject));
        when(projectRepository.hasProtectedDependentRecords(protectedProject.getId())).thenReturn(true);

        assertThatThrownBy(() -> projectService.deleteMyProject(ownerId, protectedProject.getId()))
                .isInstanceOf(ConflictException.class);
        verify(projectRepository, never()).delete(protectedProject);

        // DB-level FK RESTRICT error on flush -> 409 Conflict
        BusinessProject dbRestricted = buildProject(ownerId, "Restricted Shop", EntryMode.NEW, ProjectStatus.DRAFT);
        when(projectRepository.lockOwnedProjectRowForUpdate(dbRestricted.getId(), ownerId)).thenReturn(true);
        when(projectRepository.findById(dbRestricted.getId())).thenReturn(Optional.of(dbRestricted));
        when(projectRepository.hasProtectedDependentRecords(dbRestricted.getId())).thenReturn(false);
        doThrow(new DataIntegrityViolationException("fk violation")).when(projectRepository).flush();

        assertThatThrownBy(() -> projectService.deleteMyProject(ownerId, dbRestricted.getId()))
                .isInstanceOf(ConflictException.class);
    }

    @Test
    void returnsNotFoundForMissingProjectAndBlocksCrossOwnerReadUpdateAndDeleteWithoutUnscopedLocks() {
        UUID ownerA = UUID.randomUUID();
        UUID ownerB = UUID.randomUUID();
        UUID missingId = UUID.randomUUID();
        BusinessProject ownedByA = buildProject(ownerA, "Owner A Secret Shop", EntryMode.NEW, ProjectStatus.DRAFT);

        when(projectRepository.findById(missingId)).thenReturn(Optional.empty());
        when(projectRepository.lockOwnedProjectRowForUpdate(missingId, ownerA)).thenReturn(false);
        when(projectRepository.existsById(missingId)).thenReturn(false);
        when(projectRepository.findById(ownedByA.getId())).thenReturn(Optional.of(ownedByA));
        when(projectRepository.lockOwnedProjectRowForUpdate(ownedByA.getId(), ownerB)).thenReturn(false);
        when(projectRepository.existsById(ownedByA.getId())).thenReturn(true);

        assertThatThrownBy(() -> projectService.getMyProject(ownerA, missingId))
                .isInstanceOf(ResourceNotFoundException.class);
        assertThatThrownBy(() -> projectService.updateMyProject(ownerA, missingId, new UpdateProjectRequest(
                "Missing", null, null, null, null, null, null, null, null, null
        ))).isInstanceOf(ResourceNotFoundException.class);
        assertThatThrownBy(() -> projectService.deleteMyProject(ownerA, missingId))
                .isInstanceOf(ResourceNotFoundException.class);

        assertThatThrownBy(() -> projectService.getMyProject(ownerB, ownedByA.getId()))
                .isInstanceOf(ForbiddenException.class);
        assertThatThrownBy(() -> projectService.updateMyProject(ownerB, ownedByA.getId(), new UpdateProjectRequest(
                "Hijacked", null, null, null, null, null, null, null, null, null
        ))).isInstanceOf(ForbiddenException.class);
        assertThatThrownBy(() -> projectService.deleteMyProject(ownerB, ownedByA.getId()))
                .isInstanceOf(ForbiddenException.class);

        verify(projectRepository, never()).lockProjectRowForUpdate(any());
    }

    private void stubSaveAndFlush() {
        when(projectRepository.saveAndFlush(any(BusinessProject.class))).thenAnswer(invocation -> {
            BusinessProject project = invocation.getArgument(0);
            project.setId(UUID.randomUUID());
            project.setCreatedAt(Instant.now());
            return project;
        });
    }

    private BusinessProject buildProject(UUID ownerId, String title, EntryMode entryMode, ProjectStatus status) {
        BusinessProject project = new BusinessProject();
        project.setId(UUID.randomUUID());
        project.setEntrepreneurId(ownerId);
        project.setTitle(title);
        project.setEntryMode(entryMode);
        project.setStatus(status);
        project.setProvince("Phnom Penh");
        project.setCurrency("USD");
        project.setCreatedAt(Instant.now());
        return project;
    }

    private ProjectCoordinatesProjection projection(UUID id, Double lat, Double lon) {
        return new ProjectCoordinatesProjection() {
            @Override
            public UUID getId() {
                return id;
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
