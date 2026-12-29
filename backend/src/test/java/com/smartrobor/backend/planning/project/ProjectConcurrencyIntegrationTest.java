package com.smartrobor.backend.planning.project;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.planning.idea.dto.CreateBusinessIdeaRequest;
import com.smartrobor.backend.planning.idea.service.AiBusinessIdeaService;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.planning.project.dto.CreateProjectRequest;
import com.smartrobor.backend.planning.project.dto.UpdateProjectRequest;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.service.BusinessProjectService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.RepeatedTest;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Deterministic multi-transaction PostgreSQL 16 + PostGIS 3.4 concurrency regression tests for H1 & M3.
 * Uses real committed transactions, CountDownLatch barriers, and PostgreSQL pg_stat_activity lock-wait
 * observation rather than relying solely on Thread.sleep().
 */
@SpringBootTest
class ProjectConcurrencyIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private BusinessProjectService projectService;

    @Autowired
    private AiBusinessIdeaService ideaService;

    @Autowired
    private BusinessProjectRepository projectRepository;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private PlatformTransactionManager transactionManager;

    @RepeatedTest(3)
    void concurrentPatchDuringIdeaSelectionPreservesSelectedIdeaStatusAndCoordinates() throws Exception {
        TestFixture f = createFixture(11.5564, 104.9282);
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            CountDownLatch selectionLocked = new CountDownLatch(1);
            CountDownLatch allowSelectionCommit = new CountDownLatch(1);

            // Transaction A selects an idea and holds the PostgreSQL FOR UPDATE row lock until signaled.
            Future<BusinessProjectResponse> txA = executor.submit(() -> newTx().execute(status -> {
                BusinessProjectResponse selected = ideaService.selectIdea(f.ownerAId, f.projectId, f.ideaId);
                selectionLocked.countDown();
                awaitLatch(allowSelectionCommit);
                return selected;
            }));

            assertThat(selectionLocked.await(10, TimeUnit.SECONDS)).isTrue();

            // Transaction B executes PATCH updating ONLY title while Tx A holds the row lock.
            Future<BusinessProjectResponse> txB = executor.submit(() -> projectService.updateMyProject(
                    f.ownerAId,
                    f.projectId,
                    new UpdateProjectRequest("Edited", null, null, null, null, null, null, null, null, null)
            ));

            // Observe PostgreSQL actively waiting on a row/transaction lock rather than guessing with sleep.
            assertLockWaitObserved(f.projectId);
            assertThat(txB.isDone()).isFalse();

            // Release Transaction A -> Tx A commits selectedIdeaId + PLANNING -> Tx B acquires lock, reads fresh state, updates title.
            allowSelectionCommit.countDown();
            txA.get(10, TimeUnit.SECONDS);
            BusinessProjectResponse afterPatch = txB.get(10, TimeUnit.SECONDS);

            assertThat(afterPatch.title()).isEqualTo("Edited");
            assertThat(afterPatch.selectedIdeaId()).isEqualTo(f.ideaId);
            assertThat(afterPatch.status()).isEqualTo(ProjectStatus.PLANNING);
            assertThat(afterPatch.latitude()).isEqualTo(11.5564);
            assertThat(afterPatch.longitude()).isEqualTo(104.9282);

            // Re-read from PostgreSQL in a fresh read transaction to confirm persisted final state.
            BusinessProjectResponse persisted = projectService.getMyProject(f.ownerAId, f.projectId);
            assertThat(persisted.title()).isEqualTo("Edited");
            assertThat(persisted.selectedIdeaId()).isEqualTo(f.ideaId);
            assertThat(persisted.status()).isEqualTo(ProjectStatus.PLANNING);
            assertThat(persisted.latitude()).isEqualTo(11.5564);
            assertThat(persisted.longitude()).isEqualTo(104.9282);
        } finally {
            executor.shutdownNow();
            cleanupFixture(f);
        }
    }

    @RepeatedTest(3)
    void concurrentIdeaSelectionAndPartialBudgetPatchPreserveBothChanges() throws Exception {
        TestFixture f = createFixture(11.5564, 104.9282);
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            CountDownLatch patchLocked = new CountDownLatch(1);
            CountDownLatch allowPatchCommit = new CountDownLatch(1);

            // Transaction A performs partial budget PATCH first and holds the row lock.
            Future<BusinessProjectResponse> txBudgetPatch = executor.submit(() -> newTx().execute(status -> {
                BusinessProjectResponse updated = projectService.updateMyProject(
                        f.ownerAId,
                        f.projectId,
                        new UpdateProjectRequest(
                                null, null, new BigDecimal("4250.50"), null, null, null, null, null, null, null
                        )
                );
                patchLocked.countDown();
                awaitLatch(allowPatchCommit);
                return updated;
            }));

            assertThat(patchLocked.await(10, TimeUnit.SECONDS)).isTrue();

            // Transaction B concurrently selects an idea on the same project.
            Future<BusinessProjectResponse> txSelect = executor.submit(
                    () -> ideaService.selectIdea(f.ownerAId, f.projectId, f.ideaId)
            );

            assertLockWaitObserved(f.projectId);
            assertThat(txSelect.isDone()).isFalse();

            allowPatchCommit.countDown();
            txBudgetPatch.get(10, TimeUnit.SECONDS);
            BusinessProjectResponse afterSelect = txSelect.get(10, TimeUnit.SECONDS);

            assertThat(afterSelect.selectedIdeaId()).isEqualTo(f.ideaId);
            assertThat(afterSelect.status()).isEqualTo(ProjectStatus.PLANNING);
            assertThat(afterSelect.budgetAmount()).isEqualByComparingTo("4250.50");
            assertThat(afterSelect.latitude()).isEqualTo(11.5564);
            assertThat(afterSelect.longitude()).isEqualTo(104.9282);
        } finally {
            executor.shutdownNow();
            cleanupFixture(f);
        }
    }

    @RepeatedTest(3)
    void concurrentIdeaClearAndPatchCannotRestoreStaleSelectedIdea() throws Exception {
        TestFixture f = createFixture(10.6104, 104.1814);
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            // Select the idea first in a committed transaction.
            BusinessProjectResponse selected = ideaService.selectIdea(f.ownerAId, f.projectId, f.ideaId);
            assertThat(selected.selectedIdeaId()).isEqualTo(f.ideaId);

            CountDownLatch clearLocked = new CountDownLatch(1);
            CountDownLatch allowClearCommit = new CountDownLatch(1);

            // Transaction A clears selected_idea_id and holds the row lock.
            Future<BusinessProjectResponse> txClear = executor.submit(() -> newTx().execute(status -> {
                BusinessProjectResponse cleared = ideaService.clearSelectedIdea(f.ownerAId, f.projectId);
                clearLocked.countDown();
                awaitLatch(allowClearCommit);
                return cleared;
            }));

            assertThat(clearLocked.await(10, TimeUnit.SECONDS)).isTrue();

            // Transaction B PATCHes skills while clear is in flight; PATCH must read selectedIdeaId=null after commit.
            Future<BusinessProjectResponse> txPatch = executor.submit(() -> projectService.updateMyProject(
                    f.ownerAId,
                    f.projectId,
                    new UpdateProjectRequest(null, null, null, "Updated Skills", null, null, null, null, null, null)
            ));

            assertLockWaitObserved(f.projectId);
            assertThat(txPatch.isDone()).isFalse();

            allowClearCommit.countDown();
            txClear.get(10, TimeUnit.SECONDS);
            BusinessProjectResponse afterPatch = txPatch.get(10, TimeUnit.SECONDS);

            assertThat(afterPatch.skills()).isEqualTo("Updated Skills");
            assertThat(afterPatch.selectedIdeaId()).isNull();
            assertThat(afterPatch.latitude()).isEqualTo(10.6104);
            assertThat(afterPatch.longitude()).isEqualTo(104.1814);
        } finally {
            executor.shutdownNow();
            cleanupFixture(f);
        }
    }

    @RepeatedTest(3)
    void concurrentPatchesUpdatingDifferentFieldsPreserveAllChangesAndCoordinates() throws Exception {
        TestFixture f = createFixture(13.3671, 103.8448);
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            CountDownLatch patch1Locked = new CountDownLatch(1);
            CountDownLatch allowPatch1Commit = new CountDownLatch(1);

            Future<BusinessProjectResponse> txPatch1 = executor.submit(() -> newTx().execute(status -> {
                BusinessProjectResponse r = projectService.updateMyProject(
                        f.ownerAId,
                        f.projectId,
                        new UpdateProjectRequest("Renamed Venture", null, null, null, null, null, null, null, null, null)
                );
                patch1Locked.countDown();
                awaitLatch(allowPatch1Commit);
                return r;
            }));

            assertThat(patch1Locked.await(10, TimeUnit.SECONDS)).isTrue();

            Future<BusinessProjectResponse> txPatch2 = executor.submit(() -> projectService.updateMyProject(
                    f.ownerAId,
                    f.projectId,
                    new UpdateProjectRequest(
                            null, null, new BigDecimal("3300.00"), "Roasting", "Launch in Q2", null, null, null, null, null
                    )
            ));

            assertLockWaitObserved(f.projectId);
            assertThat(txPatch2.isDone()).isFalse();

            allowPatch1Commit.countDown();
            txPatch1.get(10, TimeUnit.SECONDS);
            BusinessProjectResponse finalState = txPatch2.get(10, TimeUnit.SECONDS);

            assertThat(finalState.title()).isEqualTo("Renamed Venture");
            assertThat(finalState.budgetAmount()).isEqualByComparingTo("3300.00");
            assertThat(finalState.skills()).isEqualTo("Roasting");
            assertThat(finalState.goals()).isEqualTo("Launch in Q2");
            assertThat(finalState.latitude()).isEqualTo(13.3671);
            assertThat(finalState.longitude()).isEqualTo(103.8448);
        } finally {
            executor.shutdownNow();
            cleanupFixture(f);
        }
    }

    @RepeatedTest(3)
    void nonOwnerMutationsFailFastWith403WithoutWaitingOnOwnerRowLock() throws Exception {
        TestFixture f = createFixture(11.5564, 104.9282);
        ExecutorService executor = Executors.newFixedThreadPool(4);
        try {
            CountDownLatch ownerLockHeld = new CountDownLatch(1);
            CountDownLatch releaseOwnerLock = new CountDownLatch(1);

            Future<?> ownerHolder = executor.submit(() -> newTx().executeWithoutResult(status -> {
                assertThat(projectRepository.lockOwnedProjectRowForUpdate(f.projectId, f.ownerAId)).isTrue();
                ownerLockHeld.countDown();
                awaitLatch(releaseOwnerLock);
            }));

            assertThat(ownerLockHeld.await(10, TimeUnit.SECONDS)).isTrue();

            // Non-owner DELETE, PATCH, and selectIdea MUST all fail immediately with 403 while owner holds lock.
            Future<?> intruderDelete = executor.submit(() -> projectService.deleteMyProject(f.ownerBId, f.projectId));
            Future<?> intruderPatch = executor.submit(() -> projectService.updateMyProject(
                    f.ownerBId,
                    f.projectId,
                    new UpdateProjectRequest("Hijacked", null, null, null, null, null, null, null, null, null)
            ));
            Future<?> intruderSelect = executor.submit(
                    () -> ideaService.selectIdea(f.ownerBId, f.projectId, f.ideaId)
            );

            assertThatThrownBy(() -> intruderDelete.get(5, TimeUnit.SECONDS))
                    .isInstanceOf(ExecutionException.class)
                    .hasCauseInstanceOf(ForbiddenException.class);
            assertThatThrownBy(() -> intruderPatch.get(5, TimeUnit.SECONDS))
                    .isInstanceOf(ExecutionException.class)
                    .hasCauseInstanceOf(ForbiddenException.class);
            assertThatThrownBy(() -> intruderSelect.get(5, TimeUnit.SECONDS))
                    .isInstanceOf(ExecutionException.class)
                    .hasCauseInstanceOf(ForbiddenException.class);

            // Missing project returns 404 immediately.
            UUID missingId = UUID.randomUUID();
            assertThatThrownBy(() -> projectService.deleteMyProject(f.ownerAId, missingId))
                    .isInstanceOf(ResourceNotFoundException.class);
            assertThatThrownBy(() -> projectService.updateMyProject(
                    f.ownerAId, missingId,
                    new UpdateProjectRequest("Nope", null, null, null, null, null, null, null, null, null)
            )).isInstanceOf(ResourceNotFoundException.class);

            // Owner's own concurrent PATCH MUST wait on PostgreSQL lock until ownerHolder releases it.
            Future<BusinessProjectResponse> ownerPatch = executor.submit(() -> projectService.updateMyProject(
                    f.ownerAId,
                    f.projectId,
                    new UpdateProjectRequest("Owner Serialized Edit", null, null, null, null, null, null, null, null, null)
            ));
            assertLockWaitObserved(f.projectId);
            assertThat(ownerPatch.isDone()).isFalse();

            releaseOwnerLock.countDown();
            ownerHolder.get(10, TimeUnit.SECONDS);
            BusinessProjectResponse result = ownerPatch.get(10, TimeUnit.SECONDS);
            assertThat(result.title()).isEqualTo("Owner Serialized Edit");
        } finally {
            executor.shutdownNow();
            cleanupFixture(f);
        }
    }

    @Test
    void ownerScopedDeleteStillProtectsFinancialHistoryUnderConcurrency() throws Exception {
        TestFixture f = createFixture(11.5564, 104.9282);
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            CountDownLatch inserted = new CountDownLatch(1);
            CountDownLatch allowCommit = new CountDownLatch(1);

            Future<?> financialWriter = executor.submit(() -> newTx().executeWithoutResult(status -> {
                jdbcTemplate.update(
                        "INSERT INTO public.financial_entries "
                                + "(id, project_id, entry_type, amount, entry_date, category, request_key) "
                                + "VALUES (?, ?, 'INCOME', 950.00, DATE '2026-12-01', 'sales', ?)",
                        UUID.randomUUID(), f.projectId, UUID.randomUUID()
                );
                inserted.countDown();
                awaitLatch(allowCommit);
            }));

            assertThat(inserted.await(10, TimeUnit.SECONDS)).isTrue();

            Future<?> deleter = executor.submit(() -> projectService.deleteMyProject(f.ownerAId, f.projectId));
            assertLockWaitObserved(f.projectId);
            assertThat(deleter.isDone()).isFalse();

            allowCommit.countDown();
            financialWriter.get(10, TimeUnit.SECONDS);

            assertThatThrownBy(() -> deleter.get(10, TimeUnit.SECONDS))
                    .isInstanceOf(ExecutionException.class)
                    .hasCauseInstanceOf(ConflictException.class);

            Integer surviving = jdbcTemplate.queryForObject(
                    "SELECT COUNT(*) FROM public.financial_entries WHERE project_id = ?",
                    Integer.class,
                    f.projectId
            );
            assertThat(surviving).isEqualTo(1);
        } finally {
            executor.shutdownNow();
            cleanupFixture(f);
        }
    }

    /**
     * Deterministically polls PostgreSQL pg_stat_activity until a backend session is observed waiting
     * on a Lock event for business_projects, avoiding brittle Thread.sleep()-only assumptions.
     */
    private void assertLockWaitObserved(UUID projectId) throws InterruptedException {
        long deadlineNanos = System.nanoTime() + TimeUnit.SECONDS.toNanos(5);
        while (System.nanoTime() < deadlineNanos) {
            Integer waiting = jdbcTemplate.queryForObject(
                    "SELECT COUNT(*) FROM pg_stat_activity "
                            + "WHERE datname = current_database() "
                            + "  AND pid <> pg_backend_pid() "
                            + "  AND wait_event_type = 'Lock' "
                            + "  AND query ILIKE '%business_projects%'",
                    Integer.class
            );
            if (waiting != null && waiting > 0) {
                return;
            }
            Thread.sleep(25);
        }
        throw new AssertionError("Expected a PostgreSQL lock wait on business_projects for project " + projectId);
    }

    private TransactionTemplate newTx() {
        TransactionTemplate tx = new TransactionTemplate(transactionManager);
        tx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        return tx;
    }

    private TestFixture createFixture(double lat, double lon) {
        String suffix = UUID.randomUUID().toString().substring(0, 8);
        UUID ownerAId = newTx().execute(status -> seedUser("conc-a-" + suffix + "@smartrobor.test").getId());
        UUID ownerBId = newTx().execute(status -> seedUser("conc-b-" + suffix + "@smartrobor.test").getId());
        UUID projectId = newTx().execute(status -> projectService.createProject(
                ownerAId,
                new CreateProjectRequest(
                        "Initial Title", EntryMode.NEW, "Phnom Penh", new BigDecimal("2000.00"),
                        "Barista", "Launch shop", null, null, lat, lon
                )
        ).id());
        UUID ideaId = newTx().execute(status -> ideaService.createIdea(
                ownerAId,
                projectId,
                new CreateBusinessIdeaRequest("Coffee Cart", "Summary", null, null, null)
        ).id());
        return new TestFixture(ownerAId, ownerBId, projectId, ideaId);
    }

    private void cleanupFixture(TestFixture f) {
        newTx().executeWithoutResult(status -> {
            jdbcTemplate.update("DELETE FROM public.financial_entries WHERE project_id = ?", f.projectId);
            jdbcTemplate.update("DELETE FROM public.business_projects WHERE id = ?", f.projectId);
            userRepository.deleteById(f.ownerAId);
            userRepository.deleteById(f.ownerBId);
        });
    }

    private User seedUser(String email) {
        User user = new User();
        user.setEmail(email);
        user.setPasswordHash(passwordEncoder.encode("Password123!"));
        user.setFullName("Concurrency User");
        user.setRole(UserRole.ENTREPRENEUR);
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        return userRepository.saveAndFlush(user);
    }

    private void awaitLatch(CountDownLatch latch) {
        try {
            if (!latch.await(10, TimeUnit.SECONDS)) {
                throw new IllegalStateException("Timed out waiting for concurrent test barrier");
            }
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while waiting for concurrent test barrier", ex);
        }
    }

    private record TestFixture(UUID ownerAId, UUID ownerBId, UUID projectId, UUID ideaId) {
    }
}
