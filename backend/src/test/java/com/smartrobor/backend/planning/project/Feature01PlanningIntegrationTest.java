package com.smartrobor.backend.planning.project;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.hamcrest.Matchers.nullValue;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.ConflictException;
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
import java.time.LocalDate;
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
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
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
 * End-to-end Sprint 1 (Feature 01: Planning & Monitoring) integration tests running against an
 * isolated PostgreSQL 16 + PostGIS 3.4 database initialized from the corrected thesis schema fixture.
 */
@SpringBootTest
class Feature01PlanningIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private WebApplicationContext webApplicationContext;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private BusinessProjectRepository projectRepository;

    @Autowired
    private BusinessProjectService projectService;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtService jwtService;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private EntityManager entityManager;

    @Autowired
    private PlatformTransactionManager transactionManager;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        this.mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();
    }

    @Test
    @Transactional
    void enforcesAuthRolesOwnerIsolationAndPostGisCoordinates() throws Exception {
        String suffix = UUID.randomUUID().toString().substring(0, 8);
        String ownerAEmail = "owner-a-" + suffix + "@smartrobor.test";
        String ownerBEmail = "owner-b-" + suffix + "@smartrobor.test";
        String providerEmail = "provider-" + suffix + "@smartrobor.test";

        // 1. Unauthenticated requests must be rejected with 401
        mockMvc.perform(get("/api/v1/projects"))
                .andExpect(status().isUnauthorized());

        // 2. Register Owner A (Khmer password), Owner B, and Provider
        String khmerPassword = "សួស្តីSmartRobor123!";
        String ownerAToken = registerAndGetToken(ownerAEmail, khmerPassword, "ENTREPRENEUR");
        String ownerBToken = registerAndGetToken(ownerBEmail, "Password123!", "ENTREPRENEUR");
        String providerToken = registerAndGetToken(providerEmail, "Password123!", "PROVIDER");

        // 2b. Case-insensitive duplicate email must be rejected with 409 Conflict
        mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "%s",
                                  "password": "Password123!",
                                  "fullName": "Duplicate Owner"
                                }
                                """.formatted(ownerAEmail.toUpperCase())))
                .andExpect(status().isConflict());

        // 2c. Login works with exact Khmer password and rejects >72 UTF-8 byte password with 401 (never 500)
        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "%s",
                                  "password": "%s"
                                }
                                """.formatted(ownerAEmail, khmerPassword)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.user.passwordHash").doesNotExist());

        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "%s",
                                  "password": "%s"
                                }
                                """.formatted(ownerAEmail, "ក".repeat(25))))
                .andExpect(status().isUnauthorized());

        // 3. Verify /api/v1/auth/me works for Owner A and seeded ADMIN, while ADMIN cannot access owner projects
        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.email").value(ownerAEmail))
                .andExpect(jsonPath("$.data.role").value("ENTREPRENEUR"));

        User admin = seedUser("admin-" + suffix + "@smartrobor.test", UserRole.ADMIN, AccountStatus.ACTIVE);
        String adminToken = jwtService.generateToken(admin);
        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.role").value("ADMIN"));

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isForbidden());

        // 4. FR-01: Provider/dual-role account gets its own empty project list (200) and can NEVER access admin tools (403).
        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(0));

        mockMvc.perform(get("/api/v1/admin/dashboard")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden());

        // 4b. WBS 1.2.2 regression: NEW project missing capital, skills, or goals is rejected with 400 + fieldErrors.
        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Incomplete Project",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.budgetAmount").exists())
                .andExpect(jsonPath("$.fieldErrors.skills").exists())
                .andExpect(jsonPath("$.fieldErrors.goals").exists());

        assertThat(projectRepository.count()).isEqualTo(0);

        // 5. Restrict search_path to public ONLY to verify schema-qualified PostGIS works when installed in 'extensions'
        entityManager.createNativeQuery("SET LOCAL search_path TO public").executeUpdate();

        // Owner A creates a NEW project with PostGIS coordinates (ignoring any spoofed entrepreneurId in payload)
        String createPayload = """
                {
                  "entrepreneurId": "%s",
                  "title": "Smart Coffee Lab",
                  "entryMode": "NEW",
                  "province": "Phnom Penh",
                  "budgetAmount": 2500.00,
                  "skills": "Coffee roasting",
                  "goals": "Launch neighborhood coffee bar",
                  "latitude": 11.5564,
                  "longitude": 104.9282
                }
                """.formatted(admin.getId());
        MvcResult createResult = mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(createPayload))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.status").value("DRAFT"))
                .andExpect(jsonPath("$.data.currency").value("USD"))
                .andExpect(jsonPath("$.data.latitude").value(11.5564))
                .andExpect(jsonPath("$.data.longitude").value(104.9282))
                .andReturn();

        JsonNode createdRoot = objectMapper.readTree(createResult.getResponse().getContentAsString());
        String projectId = createdRoot.path("data").path("id").asString();
        User ownerA = userRepository.findByEmailIgnoreCase(ownerAEmail).orElseThrow();
        assertThat(createdRoot.path("data").path("entrepreneurId").asString())
                .isEqualTo(ownerA.getId().toString());

        // 6. Owner A reads back coordinates from PostGIS and updates + clears them cleanly
        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.title").value("Smart Coffee Lab"))
                .andExpect(jsonPath("$.data.latitude").value(11.5564))
                .andExpect(jsonPath("$.data.longitude").value(104.9282));

        // Update coordinates to boundary values and verify partial PATCH preserves omitted fields
        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "latitude": -90.0,
                                  "longitude": 180.0
                                }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.title").value("Smart Coffee Lab"))
                .andExpect(jsonPath("$.data.province").value("Phnom Penh"))
                .andExpect(jsonPath("$.data.latitude").value(-90.0))
                .andExpect(jsonPath("$.data.longitude").value(180.0));

        // Read back updated boundary coordinates directly from PostGIS
        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.latitude").value(-90.0))
                .andExpect(jsonPath("$.data.longitude").value(180.0));

        // Reject conflicting clearLocation=true + coordinates
        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "clearLocation": true,
                                  "latitude": 11.5,
                                  "longitude": 104.9
                                }
                                """))
                .andExpect(status().isBadRequest());

        // Clear location and verify PostGIS column becomes NULL
        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"clearLocation\": true}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.latitude").value(nullValue()))
                .andExpect(jsonPath("$.data.longitude").value(nullValue()));

        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.latitude").value(nullValue()))
                .andExpect(jsonPath("$.data.longitude").value(nullValue()));

        // 7. Owner B AND Provider must NOT be able to view, edit, or delete Owner A's project (403 Forbidden)
        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\": \"Unauthorized Edit\"}"))
                .andExpect(status().isForbidden());

        mockMvc.perform(delete("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken))
                .andExpect(status().isForbidden());

        // 8. Owner B's project list must not include Owner A's project
        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerBToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(0));

        // 8b. Reject blank skills/goals on PATCH so persisted fields cannot be silently erased
        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"skills\": \"   \", \"goals\": \"\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.skills").exists())
                .andExpect(jsonPath("$.fieldErrors.goals").exists());

        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.skills").value("Coffee roasting"))
                .andExpect(jsonPath("$.data.goals").value("Launch neighborhood coffee bar"));

        // 8c. FR-01: Provider creates & reads own project; Owner A cannot read Provider's project;
        // Owner A switching to PROVIDER retains access to own project but never gains ADMIN access.
        MvcResult providerProjectResult = mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Provider Side Venture",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh",
                                  "budgetAmount": 0.00,
                                  "skills": "Supply logistics",
                                  "goals": "Pilot delivery service"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.budgetAmount").value(0))
                .andReturn();
        String providerProjectId = objectMapper.readTree(providerProjectResult.getResponse().getContentAsString())
                .path("data").path("id").asString();

        mockMvc.perform(get("/api/v1/projects/" + providerProjectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isForbidden());

        ownerA.setRole(UserRole.PROVIDER);
        userRepository.saveAndFlush(ownerA);
        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/v1/projects/" + providerProjectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/v1/admin/dashboard")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isForbidden());
        ownerA.setRole(UserRole.ENTREPRENEUR);
        userRepository.saveAndFlush(ownerA);

        // 9. Owner A can delete an unreferenced project cleanly
        mockMvc.perform(delete("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isNotFound());

        // 10. Suspending Owner A immediately invalidates access for existing JWTs
        ownerA.setAccountStatus(AccountStatus.SUSPENDED);
        userRepository.saveAndFlush(ownerA);

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerAToken))
                .andExpect(status().isUnauthorized());
    }

    @Test
    @Transactional
    void supportsExistingOperatingBusinessProtectedDeleteAndProjectIsolationTrigger() throws Exception {
        String suffix = UUID.randomUUID().toString().substring(0, 8);
        String ownerToken = registerAndGetToken("existing-" + suffix + "@smartrobor.test", "Password123!", "ENTREPRENEUR");

        // Acceptance Test Case 01 foundation: EXISTING business starts OPERATING without AI idea or financial plan
        MvcResult createExisting = mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Existing Neighborhood Cafe",
                                  "entryMode": "EXISTING",
                                  "province": "Siem Reap",
                                  "openedOn": "2025-05-01"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.entryMode").value("EXISTING"))
                .andExpect(jsonPath("$.data.status").value("OPERATING"))
                .andExpect(jsonPath("$.data.openedOn").value("2025-05-01"))
                .andExpect(jsonPath("$.data.selectedIdeaId").value(nullValue()))
                .andReturn();

        UUID project1Id = UUID.fromString(
                objectMapper.readTree(createExisting.getResponse().getContentAsString())
                        .path("data").path("id").asString()
        );

        // Create second project owned by the SAME entrepreneur to verify cross-project DB isolation trigger
        MvcResult createSecond = mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Second Shop Concept",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh",
                                  "budgetAmount": 1200.00,
                                  "skills": "Retail",
                                  "goals": "Open second kiosk"
                                }
                                """))
                .andExpect(status().isCreated())
                .andReturn();

        UUID project2Id = UUID.fromString(
                objectMapper.readTree(createSecond.getResponse().getContentAsString())
                        .path("data").path("id").asString()
        );

        // Acceptance Test Case 07 foundation: selected_idea_id from project2 cannot be linked to project1.
        // Use a PostgreSQL SAVEPOINT around the intentionally rejected UPDATE so the outer transaction
        // can roll back cleanly to the savepoint instead of remaining in an aborted (25P02) state.
        UUID ideaOnProject2 = UUID.randomUUID();
        jdbcTemplate.update(
                "INSERT INTO public.ai_business_ideas (id, project_id, title, summary) VALUES (?, ?, ?, ?)",
                ideaOnProject2, project2Id, "Idea on P2", "Summary"
        );

        jdbcTemplate.execute("SAVEPOINT before_cross_project_idea_update");
        try {
            assertThatThrownBy(() -> jdbcTemplate.update(
                    "UPDATE public.business_projects SET selected_idea_id = ? WHERE id = ?",
                    ideaOnProject2, project1Id
            ))
                    .isInstanceOf(DataAccessException.class)
                    .hasMessageContaining("selected_idea_id must belong to the same business_project");
        } finally {
            jdbcTemplate.execute("ROLLBACK TO SAVEPOINT before_cross_project_idea_update");
            jdbcTemplate.execute("RELEASE SAVEPOINT before_cross_project_idea_update");
        }

        // Verify same-project idea linking still succeeds under the corrected isolation trigger
        UUID ideaOnProject1 = UUID.randomUUID();
        jdbcTemplate.update(
                "INSERT INTO public.ai_business_ideas (id, project_id, title, summary) VALUES (?, ?, ?, ?)",
                ideaOnProject1, project1Id, "Idea on P1", "Summary"
        );
        jdbcTemplate.update(
                "UPDATE public.business_projects SET selected_idea_id = ? WHERE id = ?",
                ideaOnProject1, project1Id
        );
        // Clear JPA L1 cache so subsequent GET reads the JDBC-updated selected_idea_id from PostgreSQL.
        entityManager.clear();

        // Protected delete safeguard: once financial_entries reference a project, DELETE must return 409 Conflict,
        // keep the project accessible, and preserve the financial ledger row instead of cascading deletion.
        jdbcTemplate.update(
                "INSERT INTO public.financial_entries (id, project_id, entry_type, amount, entry_date, category, request_key) "
                        + "VALUES (?, ?, 'INCOME', 1800.00, DATE '2026-01-15', 'sales', ?)",
                UUID.randomUUID(), project1Id, UUID.randomUUID()
        );

        mockMvc.perform(delete("/api/v1/projects/" + project1Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isConflict());

        // Project must remain available after rejected deletion
        mockMvc.perform(get("/api/v1/projects/" + project1Id)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.id").value(project1Id.toString()))
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaOnProject1.toString()));

        Integer remainingEntries = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM public.financial_entries WHERE project_id = ?",
                Integer.class,
                project1Id
        );
        assertThat(remainingEntries).isEqualTo(1);
    }

    @Test
    @Transactional
    void projectIsolationTriggerWorksAcrossMultipleTablesWithoutRecordFieldErrors() {
        User owner = seedUser("trigger-" + UUID.randomUUID().toString().substring(0, 8) + "@smartrobor.test",
                UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);

        BusinessProjectResponse project1 = projectService.createProject(owner.getId(), new CreateProjectRequest(
                "Trigger Project 1", EntryMode.EXISTING, "Phnom Penh", new BigDecimal("2000.00"),
                null, null, null, LocalDate.of(2025, 4, 1), null, null
        ));
        BusinessProjectResponse project2 = projectService.createProject(owner.getId(), new CreateProjectRequest(
                "Trigger Project 2", EntryMode.NEW, "Siem Reap", new BigDecimal("1500.00"),
                "Sales", "Open branch", null, null, null, null
        ));

        UUID ideaOnProject2 = UUID.randomUUID();
        jdbcTemplate.update(
                "INSERT INTO public.ai_business_ideas (id, project_id, title, summary) VALUES (?, ?, ?, ?)",
                ideaOnProject2, project2.id(), "P2 Idea", "Summary"
        );

        // 1. financial_scenarios with NULL idea_id must succeed (previously crashed on missing fields in other branches)
        UUID scenarioOnProject1 = UUID.randomUUID();
        jdbcTemplate.update(
                "INSERT INTO public.financial_scenarios "
                        + "(id, project_id, idea_id, scenario_type, revision_no, orders_per_day, avg_order_price, "
                        + "operating_days, variable_cost_ratio, startup_cost_total, monthly_fixed_cost, "
                        + "projected_monthly_revenue, projected_monthly_profit, funding_gap, budget_snapshot) "
                        + "VALUES (?, ?, NULL, 'BASE', 1, 25, 2.00, 30, 50.00, 2000.00, 600.00, 1500.00, 150.00, 0.00, 2000.00)",
                scenarioOnProject1, project1.id()
        );

        // 2. financial_scenarios referencing another project's idea_id must be rejected with exact trigger error
        jdbcTemplate.execute("SAVEPOINT sp_cross_project_scenario");
        try {
            assertThatThrownBy(() -> jdbcTemplate.update(
                    "INSERT INTO public.financial_scenarios "
                            + "(id, project_id, idea_id, scenario_type, revision_no, orders_per_day, avg_order_price, "
                            + "operating_days, variable_cost_ratio, startup_cost_total, monthly_fixed_cost, "
                            + "projected_monthly_revenue, projected_monthly_profit, funding_gap, budget_snapshot) "
                            + "VALUES (?, ?, ?, 'OPTIMISTIC', 1, 30, 2.00, 30, 50.00, 2000.00, 600.00, 1800.00, 300.00, 0.00, 2000.00)",
                    UUID.randomUUID(), project1.id(), ideaOnProject2
            ))
                    .isInstanceOf(DataAccessException.class)
                    .hasMessageContaining("idea_id must belong to the same business_project");
        } finally {
            jdbcTemplate.execute("ROLLBACK TO SAVEPOINT sp_cross_project_scenario");
            jdbcTemplate.execute("RELEASE SAVEPOINT sp_cross_project_scenario");
        }

        // 3. ai_reports MONTHLY with NULL baseline_scenario_id must succeed; cross-project baseline must fail
        jdbcTemplate.update(
                "INSERT INTO public.ai_reports "
                        + "(id, project_id, baseline_scenario_id, version_no, executive_summary, report_sections_json, "
                        + "report_type, period_month, compare_mode, metrics_json) "
                        + "VALUES (?, ?, NULL, 1, 'Monthly summary', '{}'::jsonb, 'MONTHLY', DATE '2026-01-01', 'NONE', '{}'::jsonb)",
                UUID.randomUUID(), project1.id()
        );

        jdbcTemplate.execute("SAVEPOINT sp_cross_project_report");
        try {
            assertThatThrownBy(() -> jdbcTemplate.update(
                    "INSERT INTO public.ai_reports "
                            + "(id, project_id, baseline_scenario_id, version_no, executive_summary, report_sections_json, "
                            + "report_type, period_month, compare_mode, metrics_json) "
                            + "VALUES (?, ?, ?, 1, 'Invalid plan', '{}'::jsonb, 'PLAN', NULL, NULL, NULL)",
                    UUID.randomUUID(), project2.id(), scenarioOnProject1
            ))
                    .isInstanceOf(DataAccessException.class)
                    .hasMessageContaining("baseline_scenario_id must belong to the same business_project");
        } finally {
            jdbcTemplate.execute("ROLLBACK TO SAVEPOINT sp_cross_project_report");
            jdbcTemplate.execute("RELEASE SAVEPOINT sp_cross_project_report");
        }

        // 4. financial_entries with NULL quotation_id must succeed without hitting missing record field errors
        jdbcTemplate.update(
                "INSERT INTO public.financial_entries "
                        + "(id, project_id, entry_type, amount, entry_date, category, request_key, expense_scope) "
                        + "VALUES (?, ?, 'EXPENSE', 1450.00, DATE '2026-01-20', 'operations', ?, 'OPERATING')",
                UUID.randomUUID(), project1.id(), UUID.randomUUID()
        );
    }

    @Test
    void concurrentFinancialInsertCannotBeSilentlyDeletedByProjectDelete() throws Exception {
        String email = "concurrency-" + UUID.randomUUID().toString().substring(0, 8) + "@smartrobor.test";
        TransactionTemplate requiresNewTx = new TransactionTemplate(transactionManager);
        requiresNewTx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);

        User owner = requiresNewTx.execute(status -> seedUser(email, UserRole.ENTREPRENEUR, AccountStatus.ACTIVE));
        assertThat(owner).isNotNull();

        UUID projectAId = requiresNewTx.execute(status -> projectService.createProject(owner.getId(),
                new CreateProjectRequest(
                        "Concurrent Protected Shop", EntryMode.EXISTING, "Phnom Penh",
                        new BigDecimal("2500.00"), null, null, null, LocalDate.of(2025, 6, 1), null, null
                )).id());
        UUID projectBId = requiresNewTx.execute(status -> projectService.createProject(owner.getId(),
                new CreateProjectRequest(
                        "Concurrent Deleted Shop", EntryMode.EXISTING, "Phnom Penh",
                        new BigDecimal("1000.00"), null, null, null, LocalDate.of(2025, 6, 1), null, null
                )).id());

        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            // Case 1: Tx2 inserts a financial entry (taking FK FOR KEY SHARE lock on business_projects) and stays open.
            // Tx1 calls deleteMyProject(), which takes SELECT ... FOR UPDATE and MUST wait until Tx2 commits,
            // then observe the newly committed financial entry and fail with 409 Conflict instead of cascading deletion.
            CountDownLatch financialInsertedUncommitted = new CountDownLatch(1);
            CountDownLatch allowFinancialCommit = new CountDownLatch(1);

            Future<?> financialWriter = executor.submit(() -> requiresNewTx.executeWithoutResult(status -> {
                jdbcTemplate.update(
                        "INSERT INTO public.financial_entries "
                                + "(id, project_id, entry_type, amount, entry_date, category, request_key) "
                                + "VALUES (?, ?, 'INCOME', 1800.00, DATE '2026-01-15', 'sales', ?)",
                        UUID.randomUUID(), projectAId, UUID.randomUUID()
                );
                financialInsertedUncommitted.countDown();
                awaitLatch(allowFinancialCommit);
            }));

            assertThat(financialInsertedUncommitted.await(10, TimeUnit.SECONDS)).isTrue();

            Future<?> deleter = executor.submit(() -> projectService.deleteMyProject(owner.getId(), projectAId));

            // Confirm deleter is blocked on PostgreSQL SELECT ... FOR UPDATE while the financial insert tx is open.
            Thread.sleep(300);
            assertThat(deleter.isDone()).isFalse();

            // Commit the financial entry so deleter wakes up, sees it, and rejects deletion with 409 Conflict.
            allowFinancialCommit.countDown();
            financialWriter.get(10, TimeUnit.SECONDS);

            assertThatThrownBy(() -> deleter.get(10, TimeUnit.SECONDS))
                    .isInstanceOf(ExecutionException.class)
                    .hasCauseInstanceOf(ConflictException.class);

            assertThat(projectRepository.findById(projectAId)).isPresent();
            Integer survivingEntries = jdbcTemplate.queryForObject(
                    "SELECT COUNT(*) FROM public.financial_entries WHERE project_id = ?",
                    Integer.class,
                    projectAId
            );
            assertThat(survivingEntries).isEqualTo(1);

            // Case 2: Deleter holds SELECT ... FOR UPDATE on projectB first and deletes it; concurrent financial
            // insert must block behind FOR UPDATE and fail cleanly with FK violation rather than silently vanishing.
            CountDownLatch projectLockedForDelete = new CountDownLatch(1);
            CountDownLatch allowDeleteCommit = new CountDownLatch(1);

            Future<?> lockingDeleter = executor.submit(() -> requiresNewTx.executeWithoutResult(status -> {
                assertThat(projectRepository.lockOwnedProjectRowForUpdate(projectBId, owner.getId())).isTrue();
                var locked = projectRepository.findById(projectBId).orElseThrow();
                projectLockedForDelete.countDown();
                awaitLatch(allowDeleteCommit);
                assertThat(projectRepository.hasProtectedDependentRecords(projectBId)).isFalse();
                projectRepository.delete(locked);
                projectRepository.flush();
            }));

            assertThat(projectLockedForDelete.await(10, TimeUnit.SECONDS)).isTrue();

            Future<?> racingInsert = executor.submit(() -> requiresNewTx.executeWithoutResult(status ->
                    jdbcTemplate.update(
                            "INSERT INTO public.financial_entries "
                                    + "(id, project_id, entry_type, amount, entry_date, category, request_key) "
                                    + "VALUES (?, ?, 'INCOME', 500.00, DATE '2026-01-16', 'sales', ?)",
                            UUID.randomUUID(), projectBId, UUID.randomUUID()
                    )
            ));

            Thread.sleep(300);
            assertThat(racingInsert.isDone()).isFalse();

            allowDeleteCommit.countDown();
            lockingDeleter.get(10, TimeUnit.SECONDS);

            assertThatThrownBy(() -> racingInsert.get(10, TimeUnit.SECONDS))
                    .isInstanceOf(ExecutionException.class)
                    .hasCauseInstanceOf(DataIntegrityViolationException.class);

            assertThat(projectRepository.findById(projectBId)).isEmpty();
        } finally {
            executor.shutdownNow();
            requiresNewTx.executeWithoutResult(status -> {
                jdbcTemplate.update("DELETE FROM public.financial_entries WHERE project_id IN (?, ?)", projectAId, projectBId);
                jdbcTemplate.update("DELETE FROM public.business_projects WHERE id IN (?, ?)", projectAId, projectBId);
                userRepository.deleteById(owner.getId());
            });
        }
    }

    @Test
    void rollsBackProjectCreationTransactionWhenFailureOccurs() {
        String email = "rollback-" + UUID.randomUUID().toString().substring(0, 8) + "@smartrobor.test";
        TransactionTemplate txTemplate = new TransactionTemplate(transactionManager);

        User owner = txTemplate.execute(status -> seedUser(email, UserRole.ENTREPRENEUR, AccountStatus.ACTIVE));
        assertThat(owner).isNotNull();

        try {
            assertThatThrownBy(() -> txTemplate.executeWithoutResult(status -> {
                projectService.createProject(owner.getId(), new CreateProjectRequest(
                        "Should Roll Back",
                        EntryMode.NEW,
                        "Phnom Penh",
                        new BigDecimal("500.00"),
                        "Sales",
                        "Test rollback",
                        null,
                        null,
                        11.5564,
                        104.9282
                ));
                throw new IllegalStateException("Simulated failure after project insert");
            })).isInstanceOf(IllegalStateException.class);

            assertThat(projectRepository.findAllByEntrepreneurIdOrderByCreatedAtDesc(owner.getId())).isEmpty();
        } finally {
            txTemplate.executeWithoutResult(status -> userRepository.deleteById(owner.getId()));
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

    private String registerAndGetToken(String email, String password, String role) throws Exception {
        String payload = """
                {
                  "email": "%s",
                  "password": "%s",
                  "fullName": "Test User",
                  "role": "%s",
                  "languagePreference": "km"
                }
                """.formatted(email, password, role);

        MvcResult result = mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isCreated())
                .andReturn();

        JsonNode root = objectMapper.readTree(result.getResponse().getContentAsString());
        return root.path("data").path("accessToken").asString();
    }
}
