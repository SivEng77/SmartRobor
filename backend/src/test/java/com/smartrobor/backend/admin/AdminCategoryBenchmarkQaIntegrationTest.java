package com.smartrobor.backend.admin;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository.ProvincialBenchmarkRow;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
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
import org.springframework.web.context.WebApplicationContext;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * Step 4 QA integration tests:
 * 1) Cross-role & project privacy isolation (ENTREPRENEUR / PROVIDER / ADMIN).
 * 2) End-to-end Category -> Market Benchmark (category_id) -> AI Idea snapshot lookup.
 */
@SpringBootTest
class AdminCategoryBenchmarkQaIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private WebApplicationContext webApplicationContext;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtService jwtService;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private LocalBenchmarkSnapshotRepository benchmarkSnapshotRepository;

    private MockMvc mockMvc;
    private User entrepreneur;
    private User provider;
    private User admin;
    private String entrepreneurToken;
    private String providerToken;
    private String adminToken;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();

        String suffix = UUID.randomUUID().toString().substring(0, 8);
        entrepreneur = createUser("qa-ent-" + suffix + "@smartrobor.test", UserRole.ENTREPRENEUR);
        provider = createUser("qa-prov-" + suffix + "@smartrobor.test", UserRole.PROVIDER);
        admin = createUser("qa-admin-" + suffix + "@smartrobor.test", UserRole.ADMIN);

        entrepreneurToken = jwtService.generateToken(entrepreneur);
        providerToken = jwtService.generateToken(provider);
        adminToken = jwtService.generateToken(admin);
    }

    @Test
    void enforcesCrossRolePrivacyAndEndToEndCategoryBenchmarkFlow() throws Exception {
        // 1. ENTREPRENEUR creates & reads own project -> 201 / 200
        String createProjectBody = """
                {
                  "title": "QA Coffee Shop",
                  "entryMode": "NEW",
                  "province": "Phnom Penh",
                  "budgetAmount": 5000.00,
                  "skills": "Barista, Marketing",
                  "goals": "Open neighborhood cafe"
                }
                """;
        MvcResult createProjectRes = mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + entrepreneurToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(createProjectBody))
                .andExpect(status().isCreated())
                .andReturn();
        String projectId = objectMapper.readTree(createProjectRes.getResponse().getContentAsString())
                .path("data").path("id").asText();

        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + entrepreneurToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.title").value("QA Coffee Shop"));

        // 2. PROVIDER (different owner) accessing ENTREPRENEUR's project -> 403
        mockMvc.perform(get("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\": \"Hijacked Title\"}"))
                .andExpect(status().isForbidden());

        // 3. ADMIN blocked from owner project endpoints -> 403
        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(createProjectBody))
                .andExpect(status().isForbidden());

        // 4. Non-admins blocked from Admin endpoints -> 403
        mockMvc.perform(get("/api/v1/admin/categories")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + entrepreneurToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/v1/admin/categories")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden());

        // 5. E2E: ADMIN creates Category -> creates Benchmark with categoryId -> AI snapshot sees it
        MvcResult createCatRes = mockMvc.perform(post("/api/v1/admin/categories")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "nameEn": "QA Specialty Coffee",
                                  "nameKm": "កាហ្វេពិសេស QA",
                                  "listingType": "PRODUCT",
                                  "isActive": true
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.nameEn").value("QA Specialty Coffee"))
                .andReturn();
        String categoryId = objectMapper.readTree(createCatRes.getResponse().getContentAsString())
                .path("data").path("id").asText();

        String verifiedDate = LocalDate.now().toString();
        String createBenchmarkBody = """
                {
                  "categoryId": "%s",
                  "itemName": "QA Arabica Beans",
                  "benchmarkType": "MARKET_PRICE",
                  "province": "Phnom Penh",
                  "minCostUsd": 9.50,
                  "maxCostUsd": 14.00,
                  "unitLabel": "kg",
                  "sourceOrg": "Ministry of Commerce",
                  "lastVerifiedAt": "%s"
                }
                """.formatted(categoryId, verifiedDate);

        MvcResult createBenchRes = mockMvc.perform(post("/api/v1/admin/benchmarks")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(createBenchmarkBody))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.categoryId").value(categoryId))
                .andReturn();
        String benchmarkId = objectMapper.readTree(createBenchRes.getResponse().getContentAsString())
                .path("data").path("id").asText();

        // Confirm listBenchmarks returns categoryId and categoryNameEn
        MvcResult listBenchRes = mockMvc.perform(get("/api/v1/admin/benchmarks")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                        .param("search", "QA Arabica Beans"))
                .andExpect(status().isOk())
                .andReturn();
        JsonNode firstItem = objectMapper.readTree(listBenchRes.getResponse().getContentAsString())
                .path("data").path("items").get(0);
        assertThat(firstItem.path("categoryId").asText()).isEqualTo(categoryId);
        assertThat(firstItem.path("categoryNameEn").asText()).isEqualTo("QA Specialty Coffee");

        // Confirm AI snapshot query sees the benchmark with active category path
        List<ProvincialBenchmarkRow> snapshots =
                benchmarkSnapshotRepository.findByProvinceWithCategory("Phnom Penh", "Phnom Penh");
        assertThat(snapshots).anySatisfy(row -> {
            assertThat(row.citation().id().toString()).isEqualTo(benchmarkId);
            assertThat(row.citation().categoryId().toString()).isEqualTo(categoryId);
            assertThat(row.categoryPathActive()).isTrue();
        });

        // Clean up test rows
        jdbcTemplate.update("DELETE FROM public.market_benchmarks WHERE id = ?", UUID.fromString(benchmarkId));
        jdbcTemplate.update("DELETE FROM public.product_categories WHERE id = ?", UUID.fromString(categoryId));
        jdbcTemplate.update("DELETE FROM public.business_projects WHERE id = ?", UUID.fromString(projectId));
        jdbcTemplate.update("DELETE FROM public.users WHERE id IN (?, ?, ?)",
                entrepreneur.getId(), provider.getId(), admin.getId());
    }

    private User createUser(String email, UserRole role) {
        User u = new User();
        u.setEmail(email);
        u.setFullName("QA " + role.name());
        u.setPasswordHash(passwordEncoder.encode("StrongPass!123"));
        u.setRole(role);
        u.setAccountStatus(AccountStatus.ACTIVE);
        u.setLanguagePreference("en");
        return userRepository.saveAndFlush(u);
    }
}
