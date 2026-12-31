package com.smartrobor.backend.planning.idea;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.hamcrest.Matchers.nullValue;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.planning.idea.dto.CreateBusinessIdeaRequest;
import com.smartrobor.backend.planning.idea.repository.AiBusinessIdeaRepository;
import com.smartrobor.backend.planning.idea.service.AiBusinessIdeaService;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.planning.project.dto.CreateProjectRequest;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.service.BusinessProjectService;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import jakarta.persistence.EntityManager;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.context.WebApplicationContext;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * End-to-end SP1-05 integration tests running against an isolated PostgreSQL 16 + PostGIS 3.4 database
 * verifying JSONB persistence, idea comparison/selection, existing-business skip flow, project isolation
 * (Test Case 07), cross-owner blocking, and circular FK delete safety.
 */
@SpringBootTest
class AiBusinessIdeaIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private WebApplicationContext webApplicationContext;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private AiBusinessIdeaRepository ideaRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtService jwtService;

    @Autowired
    private EntityManager entityManager;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private PlatformTransactionManager transactionManager;

    @Autowired
    private BusinessProjectService projectService;

    @Autowired
    private AiBusinessIdeaService ideaService;

    @Autowired
    private BusinessProjectRepository projectRepository;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        this.mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();
    }

    @Test
    @Transactional
    void supportsIdeaComparisonSelectionRisksExistingSkipAndStrictIsolation() throws Exception {
        String suffix = UUID.randomUUID().toString().substring(0, 8);
        String ownerAToken = registerAndGetToken("ideas-owner-a-" + suffix + "@smartrobor.test", "ENTREPRENEUR");
        String ownerBToken = registerAndGetToken("ideas-owner-b-" + suffix + "@smartrobor.test", "ENTREPRENEUR");
        String providerToken = registerAndGetToken("ideas-provider-" + suffix + "@smartrobor.test", "PROVIDER");

        User admin = seedUser("ideas-admin-" + suffix + "@smartrobor.test", UserRole.ADMIN, AccountStatus.ACTIVE);
        String adminToken = jwtService.generateToken(admin);

        // 1. Owner A creates two NEW projects (with PostGIS coordinates on P1) and one EXISTING project
        String projectA1Id = createProject(ownerAToken, """
                {
                  "title": "Phnom Penh Coffee Launch",
                  "entryMode": "NEW",
                  "province": "Phnom Penh",
                  "budgetAmount": 2500.00,
                  "skills": "Coffee roasting",
                  "goals": "Break even in 6 months",
                  "latitude": 11.5564,
                  "longitude": 104.9282
                }
                """);

        String projectA2Id = createProject(ownerAToken, """
                {
                  "title": "Siem Reap Bakery Concept",
                  "entryMode": "NEW",
                  "province": "Siem Reap",
                  "budgetAmount": 3500.00,
                  "skills": "Baking",
                  "goals": "Serve breakfast pastries"
                }
                """);

        String existingProjectId = createProject(ownerAToken, """
                {
                  "title": "Existing Noodle Shop",
                  "entryMode": "EXISTING",
                  "province": "Battambang",
                  "openedOn": "2025-05-01"
                }
                """);

        String projectBId = createProject(ownerBToken, """
                {
                  "title": "Owner B Grocery",
                  "entryMode": "NEW",
                  "province": "Phnom Penh",
                  "budgetAmount": 4000.00,
                  "skills": "Retail",
                  "goals": "Steady monthly profit"
                }
                """);

        // 2. Existing owner skips the idea screen completely: selectedIdeaId stays null and ideas list is empty
        mockMvc.perform(get("/api/v1/projects/" + existingProjectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("OPERATING"))
                .andExpect(jsonPath("$.data.selectedIdeaId").value(nullValue()));

        mockMvc.perform(get("/api/v1/projects/" + existingProjectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(0));

        // 3. Owner A saves a batch of 2 candidate ideas with Khmer/English risks, assumptions, and checklist on P1
        MvcResult batchResult = mockMvc.perform(post("/api/v1/projects/" + projectA1Id + "/ideas/batch")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "ideas": [
                                    {
                                      "title": "តូបកាហ្វេទឹកកកជិតសាកលវិទ្យាល័យ",
                                      "summary": "Low-overhead iced coffee stand targeting university students",
                                      "assumptions": {
                                        "monthlyRentUsd": 250,
                                        "sourceOrg": "pilot",
                                        "lastVerifiedAt": "2026-12-01"
                                      },
                                      "risks": [
                                        {
                                          "title": "High nearby competition",
                                          "severity": "MEDIUM",
                                          "mitigation": "Offer loyalty card and Khmer specialty drinks"
                                        }
                                      ],
                                      "validationChecklist": [
                                        "Count morning student foot traffic for 5 days",
                                        "Confirm stall rental terms with landlord"
                                      ]
                                    },
                                    {
                                      "title": "Mobile Espresso Cart",
                                      "summary": "Flexible cart serving office buildings during morning commute",
                                      "assumptions": {
                                        "equipmentUsd": 1400
                                      },
                                      "risks": [
                                        {
                                          "title": "Rainy season slowdown",
                                          "severity": "HIGH"
                                        }
                                      ]
                                    }
                                  ]
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.length()").value(2))
                .andExpect(jsonPath("$.data[0].risks[0].severity").value("MEDIUM"))
                .andExpect(jsonPath("$.data[0].selected").value(false))
                .andReturn();

        JsonNode batchData = objectMapper.readTree(batchResult.getResponse().getContentAsString()).path("data");
        String ideaA1FirstId = batchData.get(0).path("id").asString();
        String ideaA1SecondId = batchData.get(1).path("id").asString();

        // Save 1 idea on Owner A's second project (P2) and 1 idea on Owner B's project
        String ideaOnProjectA2Id = createSingleIdea(ownerAToken, projectA2Id, "Khmer Pastry Shop");
        String ideaOnProjectBId = createSingleIdea(ownerBToken, projectBId, "Owner B Mini Mart");

        // 4. Owner A selects Idea 1 on P1 -> status advances DRAFT -> PLANNING and coordinates are preserved
        mockMvc.perform(put("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaA1FirstId + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaA1FirstId))
                .andExpect(jsonPath("$.data.status").value("PLANNING"))
                .andExpect(jsonPath("$.data.latitude").value(11.5564))
                .andExpect(jsonPath("$.data.longitude").value(104.9282));

        // Verify GET /ideas returns only P1's 2 ideas and flags Idea 1 as selected
        mockMvc.perform(get("/api/v1/projects/" + projectA1Id + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(2));

        mockMvc.perform(get("/api/v1/projects/" + projectA1Id + "/ideas/" + ideaA1FirstId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selected").value(true))
                .andExpect(jsonPath("$.data.assumptions.monthlyRentUsd").value(250))
                .andExpect(jsonPath("$.data.validationChecklist.length()").value(2));

        // 5. Acceptance Test Case 07: Same owner CANNOT link P2's idea to P1 or read/delete P2's idea via P1
        mockMvc.perform(put("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaOnProjectA2Id + "\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("Selected idea must belong to the same business project"));

        mockMvc.perform(get("/api/v1/projects/" + projectA1Id + "/ideas/" + ideaOnProjectA2Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isNotFound());

        mockMvc.perform(delete("/api/v1/projects/" + projectA1Id + "/ideas/" + ideaOnProjectA2Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isNotFound());

        // Confirm P2's idea survived untouched and P1 kept both selectedIdeaId and status unchanged
        assertThat(ideaRepository.findById(UUID.fromString(ideaOnProjectA2Id))).isPresent();
        mockMvc.perform(get("/api/v1/projects/" + projectA1Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaA1FirstId))
                .andExpect(jsonPath("$.data.status").value("PLANNING"));

        // 6. Cross-owner and RBAC isolation: Owner B and Admin are blocked (403); Provider cannot access Owner A's project (403)
        mockMvc.perform(get("/api/v1/projects/" + projectA1Id + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(put("/api/v1/projects/" + projectBId + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaA1FirstId + "\"}"))
                .andExpect(status().isForbidden());

        mockMvc.perform(put("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaOnProjectBId + "\"}"))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/v1/projects/" + projectA1Id + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/v1/projects/" + projectA1Id + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(put("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaA1SecondId + "\"}"))
                .andExpect(status().isForbidden());

        mockMvc.perform(delete("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/v1/projects/" + projectA1Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaA1FirstId))
                .andExpect(jsonPath("$.data.status").value("PLANNING"));

        mockMvc.perform(delete("/api/v1/projects/" + UUID.randomUUID() + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isNotFound());

        // 7. Clearing selected-idea works cleanly and preserves PostGIS coordinates
        mockMvc.perform(delete("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(nullValue()))
                .andExpect(jsonPath("$.data.latitude").value(11.5564))
                .andExpect(jsonPath("$.data.longitude").value(104.9282));

        // 8. Re-selecting Idea 1 and deleting that selected idea clears selectedIdeaId cleanly
        mockMvc.perform(put("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaA1FirstId + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaA1FirstId));

        mockMvc.perform(delete("/api/v1/projects/" + projectA1Id + "/ideas/" + ideaA1FirstId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/v1/projects/" + projectA1Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(nullValue()));

        // 9. Select remaining Idea 2, then delete the entire unreferenced project cleanly (verifies circular FK cascade)
        mockMvc.perform(put("/api/v1/projects/" + projectA1Id + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaA1SecondId + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaA1SecondId));

        mockMvc.perform(delete("/api/v1/projects/" + projectA1Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk());

        // Clear JPA L1 cache so findById queries PostgreSQL and verifies ON DELETE CASCADE removed the child idea.
        entityManager.clear();
        assertThat(ideaRepository.findById(UUID.fromString(ideaA1SecondId))).isEmpty();
    }

    @Test
    @Transactional
    void invalidBatchEntryRollsBackEntireBatchWithoutPartialSaves() throws Exception {
        String suffix = UUID.randomUUID().toString().substring(0, 8);
        String ownerToken = registerAndGetToken("batch-rollback-" + suffix + "@smartrobor.test", "ENTREPRENEUR");
        String projectId = createProject(ownerToken, """
                {
                  "title": "Atomic Batch Test",
                  "entryMode": "NEW",
                  "province": "Phnom Penh",
                  "budgetAmount": 1500.00,
                  "skills": "Sales",
                  "goals": "Test atomic batch save"
                }
                """);

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/batch")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "ideas": [
                                    {
                                      "title": "Valid First Idea",
                                      "summary": "Should not persist when second idea fails"
                                    },
                                    {
                                      "title": "Invalid Second Idea",
                                      "summary": "Has scalar risks value",
                                      "risks": 12345
                                    }
                                  ]
                                }
                                """))
                .andExpect(status().isBadRequest());

        assertThat(ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(UUID.fromString(projectId))).isEmpty();
    }

    @Test
    @Transactional
    void deletingIdeaReferencedByFinancialScenarioReturns409AndPreservesHistory() throws Exception {
        String suffix = UUID.randomUUID().toString().substring(0, 8);
        String ownerToken = registerAndGetToken("idea-scenario-409-" + suffix + "@smartrobor.test", "ENTREPRENEUR");
        String projectId = createProject(ownerToken, """
                {
                  "title": "Protected Scenario Project",
                  "entryMode": "NEW",
                  "province": "Phnom Penh",
                  "budgetAmount": 2000.00,
                  "skills": "Coffee roasting",
                  "goals": "Validate scenario link"
                }
                """);

        String ideaId = createSingleIdea(ownerToken, projectId, "Coffee Roastery");
        mockMvc.perform(put("/api/v1/projects/" + projectId + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaId + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaId));

        UUID projectUuid = UUID.fromString(projectId);
        UUID ideaUuid = UUID.fromString(ideaId);
        jdbcTemplate.update(
                "INSERT INTO public.financial_scenarios "
                        + "(id, project_id, idea_id, scenario_type, revision_no, orders_per_day, avg_order_price, "
                        + "operating_days, variable_cost_ratio, startup_cost_total, monthly_fixed_cost, "
                        + "projected_monthly_revenue, projected_monthly_profit, funding_gap, budget_snapshot) "
                        + "VALUES (?, ?, ?, 'BASE', 1, 25, 2.00, 30, 50.00, 2000.00, 600.00, 1500.00, 150.00, 0.00, 2000.00)",
                UUID.randomUUID(), projectUuid, ideaUuid
        );

        mockMvc.perform(delete("/api/v1/projects/" + projectId + "/ideas/" + ideaId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.message").value("Cannot delete business idea while financial scenarios reference it"));

        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaId));

        entityManager.clear();
        assertThat(ideaRepository.findById(ideaUuid)).isPresent();
        Integer linkedScenarios = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM public.financial_scenarios WHERE idea_id = ?",
                Integer.class,
                ideaUuid
        );
        assertThat(linkedScenarios).isEqualTo(1);
    }

    @Test
    void ownerScopedLockSerializesOwnerWritesWithoutBlockingIntruders() throws Exception {
        String suffix = UUID.randomUUID().toString().substring(0, 8);
        TransactionTemplate requiresNewTx = new TransactionTemplate(transactionManager);
        requiresNewTx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);

        User ownerA = null;
        User ownerB = null;
        UUID projectId = null;
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            User createdOwnerA = requiresNewTx.execute(status ->
                    seedUser("lock-owner-a-" + suffix + "@smartrobor.test", UserRole.ENTREPRENEUR, AccountStatus.ACTIVE));
            User createdOwnerB = requiresNewTx.execute(status ->
                    seedUser("lock-owner-b-" + suffix + "@smartrobor.test", UserRole.ENTREPRENEUR, AccountStatus.ACTIVE));
            ownerA = createdOwnerA;
            ownerB = createdOwnerB;
            assertThat(ownerA).isNotNull();
            assertThat(ownerB).isNotNull();

            UUID ownerAId = ownerA.getId();
            UUID ownerBId = ownerB.getId();

            UUID createdProjectId = requiresNewTx.execute(status -> projectService.createProject(
                    ownerAId,
                    new CreateProjectRequest(
                            "Lock Test", EntryMode.NEW, "Phnom Penh", new BigDecimal("1000.00"),
                            "Sales", "Verify owner lock", null, null, null, null
                    )
            ).id());
            projectId = createdProjectId;
            assertThat(projectId).isNotNull();

            UUID lockedProjectId = projectId;
            UUID ideaId = requiresNewTx.execute(status -> ideaService.createIdea(
                    ownerAId,
                    lockedProjectId,
                    new CreateBusinessIdeaRequest("Lock Idea", "Summary", null, null, null)
            ).id());
            assertThat(ideaId).isNotNull();

            CountDownLatch locked = new CountDownLatch(1);
            CountDownLatch allowCommit = new CountDownLatch(1);

            Future<?> holder = executor.submit(() -> requiresNewTx.executeWithoutResult(status -> {
                assertThat(projectRepository.lockOwnedProjectRowForUpdate(lockedProjectId, ownerAId)).isTrue();
                locked.countDown();
                awaitLatch(allowCommit);
            }));

            assertThat(locked.await(10, TimeUnit.SECONDS)).isTrue();

            // Non-owner must fail immediately with 403 without waiting on Owner A's active FOR UPDATE lock.
            Future<?> intruder = executor.submit(() -> ideaService.clearSelectedIdea(ownerBId, lockedProjectId));
            assertThatThrownBy(() -> intruder.get(5, TimeUnit.SECONDS))
                    .isInstanceOf(ExecutionException.class)
                    .hasCauseInstanceOf(ForbiddenException.class);

            // Owner A's own concurrent write must wait until the active FOR UPDATE lock commits.
            Future<BusinessProjectResponse> ownerSelect = executor.submit(
                    () -> ideaService.selectIdea(ownerAId, lockedProjectId, ideaId)
            );
            Thread.sleep(300);
            assertThat(ownerSelect.isDone()).isFalse();

            allowCommit.countDown();
            holder.get(10, TimeUnit.SECONDS);

            BusinessProjectResponse selected = ownerSelect.get(10, TimeUnit.SECONDS);
            assertThat(selected.selectedIdeaId()).isEqualTo(ideaId);
        } finally {
            executor.shutdownNow();
            UUID cleanupProjectId = projectId;
            User cleanupOwnerA = ownerA;
            User cleanupOwnerB = ownerB;
            requiresNewTx.executeWithoutResult(status -> {
                if (cleanupProjectId != null) {
                    jdbcTemplate.update("DELETE FROM public.business_projects WHERE id = ?", cleanupProjectId);
                }
                if (cleanupOwnerA != null) {
                    userRepository.deleteById(cleanupOwnerA.getId());
                }
                if (cleanupOwnerB != null) {
                    userRepository.deleteById(cleanupOwnerB.getId());
                }
            });
        }
    }

    private void awaitLatch(CountDownLatch latch) {
        try {
            if (!latch.await(10, TimeUnit.SECONDS)) {
                throw new IllegalStateException("Timed out waiting for concurrent test latch");
            }
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while waiting for concurrent test latch", ex);
        }
    }

    private String createProject(String token, String jsonBody) throws Exception {
        MvcResult result = mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(jsonBody))
                .andExpect(status().isCreated())
                .andReturn();
        return objectMapper.readTree(result.getResponse().getContentAsString()).path("data").path("id").asString();
    }

    private String createSingleIdea(String token, String projectId, String title) throws Exception {
        MvcResult result = mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "%s",
                                  "summary": "Candidate business concept with local risks",
                                  "risks": [{"title": "Supply cost fluctuation", "severity": "LOW"}]
                                }
                                """.formatted(title)))
                .andExpect(status().isCreated())
                .andReturn();
        return objectMapper.readTree(result.getResponse().getContentAsString()).path("data").path("id").asString();
    }

    private String registerAndGetToken(String email, String role) throws Exception {
        MvcResult result = mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "%s",
                                  "password": "Password123!",
                                  "fullName": "Test User",
                                  "role": "%s",
                                  "languagePreference": "km"
                                }
                                """.formatted(email, role)))
                .andExpect(status().isCreated())
                .andReturn();
        return objectMapper.readTree(result.getResponse().getContentAsString()).path("data").path("accessToken").asString();
    }

    private User seedUser(String email, UserRole role, AccountStatus status) {
        User user = new User();
        user.setEmail(email);
        user.setPasswordHash(passwordEncoder.encode("SeededPass123!"));
        user.setFullName("Seeded " + role.name());
        user.setRole(role);
        user.setAccountStatus(status);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        return userRepository.saveAndFlush(user);
    }
}
