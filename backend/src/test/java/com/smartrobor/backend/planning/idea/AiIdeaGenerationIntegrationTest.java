package com.smartrobor.backend.planning.idea;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.doReturn;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.reset;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.planning.idea.model.AiBusinessIdea;
import com.smartrobor.backend.planning.idea.repository.AiBusinessIdeaRepository;
import com.smartrobor.backend.planning.project.dto.CreateProjectRequest;
import com.smartrobor.backend.planning.project.dto.UpdateProjectRequest;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.service.BusinessProjectService;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import com.smartrobor.backend.support.FastApiV75TestFixtures;
import java.math.BigDecimal;
import java.sql.Date;
import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.context.WebApplicationContext;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.node.ObjectNode;

/**
 * Full end-to-end integration tests for POST /api/v1/projects/{projectId}/ideas/generate running against
 * an isolated Testcontainers PostgreSQL 16 + PostGIS 3.4 database with real JPA repositories, real
 * users, business_projects, product_categories, market_benchmarks, and ai_business_ideas JSONB persistence.
 *
 * Intentionally NOT annotated with @Transactional so authentic production transaction boundaries
 * (Phase 1 readTx -> Phase 2 non-transactional AI HTTP I/O -> Phase 3 writeTx) are verified directly.
 */
@SpringBootTest
class AiIdeaGenerationIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private WebApplicationContext webApplicationContext;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private BusinessProjectService projectService;

    @Autowired
    private AiBusinessIdeaRepository ideaRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtService jwtService;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private PlatformTransactionManager transactionManager;

    @MockitoBean
    private FastApiAiClient fastApiAiClient;

    private MockMvc mockMvc;

    private final List<UUID> createdBenchmarkIds = new ArrayList<>();
    private final List<UUID> createdCategoryIds = new ArrayList<>();
    private final List<UUID> createdProjectIds = new ArrayList<>();
    private final List<UUID> createdUserIds = new ArrayList<>();

    @BeforeEach
    void setUp() {
        reset(fastApiAiClient);
        this.mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();
    }

    @AfterEach
    void tearDown() {
        TransactionTemplate tx = newTx();
        tx.executeWithoutResult(status -> {
            for (UUID benchmarkId : createdBenchmarkIds) {
                jdbcTemplate.update("DELETE FROM public.market_benchmarks WHERE id = ?", benchmarkId);
            }
            // Delete child categories before parent categories to respect parent_id ON DELETE RESTRICT.
            for (int i = createdCategoryIds.size() - 1; i >= 0; i--) {
                jdbcTemplate.update("DELETE FROM public.product_categories WHERE id = ?", createdCategoryIds.get(i));
            }
            for (UUID projectId : createdProjectIds) {
                jdbcTemplate.update("DELETE FROM public.business_projects WHERE id = ?", projectId);
            }
            for (UUID userId : createdUserIds) {
                jdbcTemplate.update("DELETE FROM public.users WHERE id = ?", userId);
            }
        });
        createdBenchmarkIds.clear();
        createdCategoryIds.clear();
        createdProjectIds.clear();
        createdUserIds.clear();
    }

    @Test
    void fullWorkflowPersistsIdeasRealBenchmarksPostGisProfileAndProvesNoTransactionDuringAiCall() throws Exception {
        User owner = seedEntrepreneur("km");
        User intruder = seedEntrepreneur("en");
        String ownerToken = jwtService.generateToken(owner);
        String intruderToken = jwtService.generateToken(intruder);

        UUID projectId = createProject(
                owner.getId(), "Phnom Penh Coffee Launch", "Phnom Penh",
                new BigDecimal("2500.00"), "Barista, Sales", "Break even in 6 months",
                11.5564, 104.9282
        );

        // Approved hierarchy: Food and beverage -> Cafe (specific taxonomy_id='cafe') -> Coffee Equipment.
        UUID sectorCatId = insertCategory(null, "Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ", "PRODUCT", true);
        UUID cafeCatId = insertCategory(sectorCatId, "Cafe", "កាហ្វេ", "PRODUCT", true);
        UUID childCatId = insertCategory(cafeCatId, "Coffee Equipment", "ឧបករណ៍កាហ្វេ", "PRODUCT", true);
        LocalDate recentDate = LocalDate.now().minusDays(10);
        UUID benchmarkId = insertBenchmark(
                childCatId, "MARKET_PRICE", "Commercial Espresso Machine", "Phnom Penh",
                new BigDecimal("780.50"), new BigDecimal("1450.25"), "set", "pilot", recentDate
        );

        AtomicBoolean txActiveDuringAiCall = new AtomicBoolean(true);
        AtomicReference<FastApiRecommendRequest> capturedRequest = new AtomicReference<>();

        when(fastApiAiClient.recommendV75(any(FastApiRecommendRequest.class))).thenAnswer(inv -> {
            txActiveDuringAiCall.set(TransactionSynchronizationManager.isActualTransactionActive());
            capturedRequest.set(inv.getArgument(0));
            return FastApiV75TestFixtures.recommendResponse(
                    objectMapper,
                    "PARTIAL_RECOMMENDATIONS",
                    3,
                    List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
            );
        });

        // Cross-owner must be blocked with 403 before any AI call occurs.
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + intruderToken))
                .andExpect(status().isForbidden());
        verify(fastApiAiClient, never()).recommendV75(any());

        // Owner triggers full end-to-end generation.
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"topN\": 3, \"emergencyReserve\": 400.00}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.recommendationStatus").value("PARTIAL_RECOMMENDATIONS"))
                .andExpect(jsonPath("$.data.profitabilityPredictionEnabled").value(false))
                .andExpect(jsonPath("$.data.disclaimer").isNotEmpty())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(1))
                .andExpect(jsonPath("$.data.ideas.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].title").value("រទេះលក់កាហ្វេចល័ត"));

        // Verify NO PostgreSQL transaction was active during the external AI call.
        assertThat(txActiveDuringAiCall.get()).isFalse();

        // Verify outgoing FastAPI profile matches real PostgreSQL project + PostGIS coordinates.
        FastApiRecommendRequest sent = capturedRequest.get();
        assertThat(sent).isNotNull();
        assertThat(sent.profile().province()).isEqualTo("Phnom Penh");
        assertThat(sent.profile().latitude()).isEqualTo(11.5564);
        assertThat(sent.profile().longitude()).isEqualTo(104.9282);
        assertThat(sent.profile().investmentBudget()).isEqualTo(2500.0);
        assertThat(sent.profile().emergencyReserve()).isEqualTo(400.0);
        assertThat(sent.profile().preferredLanguage()).isEqualTo("km");

        // Verify real JSONB persistence and exact PostgreSQL UUID, numeric(14,2), date, and risk read-back.
        List<AiBusinessIdea> savedIdeas = ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(projectId);
        assertThat(savedIdeas).hasSize(1);
        AiBusinessIdea saved = savedIdeas.get(0);
        JsonNode assumptions = saved.getAssumptionsJson();
        assertThat(assumptions.path("suitabilityIsProbability").asBoolean()).isFalse();
        assertThat(assumptions.path("profitabilityPredictionEnabled").asBoolean()).isFalse();
        assertThat(assumptions.path("localMarketDataStatus").asString()).isEqualTo("AVAILABLE");

        JsonNode attachedBenchmark = assumptions.path("localDbBenchmarks").get(0);
        assertThat(attachedBenchmark.path("id").asString()).isEqualTo(benchmarkId.toString());
        assertThat(attachedBenchmark.path("categoryId").asString()).isEqualTo(childCatId.toString());
        assertThat(attachedBenchmark.path("categoryNameEn").asString()).isEqualTo("Coffee Equipment");
        assertThat(attachedBenchmark.path("benchmarkType").asString()).isEqualTo("MARKET_PRICE");
        assertThat(attachedBenchmark.path("minCostUsd").decimalValue()).isEqualByComparingTo("780.50");
        assertThat(attachedBenchmark.path("maxCostUsd").decimalValue()).isEqualByComparingTo("1450.25");
        assertThat(attachedBenchmark.path("unitLabel").asString()).isEqualTo("set");
        assertThat(attachedBenchmark.path("sourceOrg").asString()).isEqualTo("pilot");
        assertThat(attachedBenchmark.path("lastVerifiedAt").asString()).isEqualTo(recentDate.toString());

        assertThat(saved.getRisksJson().path("businessRiskSummary").path("overall_level").asString())
                .isEqualTo("MODERATE");
        assertThat(saved.getRisksJson().path("dataUncertaintySummary").path("overall_level").asString())
                .isEqualTo("MODERATE");
        assertThat(saved.getRisksJson().path("topRisks").get(0).path("category").asString())
                .isEqualTo("competition_risk");
        assertThat(saved.getRisksJson().path("topRisks").get(0).path("level").asString()).isEqualTo("HIGH");
        assertThat(saved.getValidationChecklistJson().get(0).asString()).contains("Collect 3 local quotes");
    }

    @Test
    void reproducesCodexFrozenShrimpSiblingCaseAndEnforcesRealPostgresCategoryTreeRules() throws Exception {
        User owner = seedEntrepreneur("en");
        String token = jwtService.generateToken(owner);

        // Isolated province ("Stung Treng") with real PostgreSQL category tree reproducing Codex R1.
        UUID projectId = createProject(
                owner.getId(), "Stung Treng Coffee Cart", "Stung Treng",
                new BigDecimal("2500.00"), "Barista", "Launch street coffee cart",
                13.5259, 105.9683
        );

        UUID foodParentId = insertCategory(null, "Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ", "PRODUCT", true);
        UUID seafoodSiblingId = insertCategory(foodParentId, "Seafood", "គ្រឿងសមុទ្រ", "PRODUCT", true);
        UUID inactiveParentId = insertCategory(null, "Food and beverage", "ម្ហូបអាហារ", "PRODUCT", false);
        UUID childUnderInactiveParentId = insertCategory(inactiveParentId, "Cafe", "កាហ្វេ", "PRODUCT", true);
        UUID activeCafeId = insertCategory(foodParentId, "Cafe", "កាហ្វេ", "PRODUCT", true);
        UUID inactiveChildId = insertCategory(activeCafeId, "Coffee Machines", "ម៉ាស៊ីនកាហ្វេ", "PRODUCT", false);
        UUID activeChildId = insertCategory(activeCafeId, "Coffee Equipment", "ឧបករណ៍កាហ្វេ", "PRODUCT", true);

        LocalDate freshDate = LocalDate.now().minusDays(3);

        // 1. Codex R1 case: Frozen shrimp under Food and beverage -> Seafood (sibling!) + broad parent only +
        //    inactive parent + inactive child + future verification date. None may mark coffee AVAILABLE!
        insertBenchmark(seafoodSiblingId, "MARKET_PRICE", "Frozen shrimp", "Stung Treng",
                new BigDecimal("8.50"), new BigDecimal("12.00"), "kg", "pilot", freshDate);
        insertBenchmark(foodParentId, "MARKET_PRICE", "Generic Food Table", "Stung Treng",
                new BigDecimal("40.00"), new BigDecimal("80.00"), "unit", "pilot", freshDate);
        insertBenchmark(childUnderInactiveParentId, "MARKET_PRICE", "Inactive Parent Espresso", "Stung Treng",
                new BigDecimal("500.00"), new BigDecimal("900.00"), "set", "pilot", freshDate);
        insertBenchmark(inactiveChildId, "MARKET_PRICE", "Inactive Child Grinder", "Stung Treng",
                new BigDecimal("200.00"), new BigDecimal("350.00"), "set", "pilot", freshDate);
        insertBenchmark(activeCafeId, "MARKET_PRICE", "Future-Dated Cart", "Stung Treng",
                new BigDecimal("600.00"), new BigDecimal("900.00"), "set", "pilot", LocalDate.now().plusDays(20));

        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                1,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"topN\": 1}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.localMarketDataMessage").value("Data unavailable"))
                .andExpect(jsonPath("$.data.assumptionLabel").value("SIMULATED_ASSUMPTIONS_ONLY"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(0))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(0))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.broadSectorContextBenchmarks.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.unverifiedDateBenchmarkReferences.length()").value(1));

        // Read back directly from PostgreSQL to verify Frozen shrimp was never persisted in localDbBenchmarks.
        List<AiBusinessIdea> phase1Ideas = ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(projectId);
        assertThat(phase1Ideas).hasSize(1);
        assertThat(phase1Ideas.get(0).getAssumptionsJson().path("localDbBenchmarks")).isEmpty();
        assertThat(phase1Ideas.get(0).getAssumptionsJson().toString()).doesNotContain("Frozen shrimp");

        // 2. Add a legitimate active child under Food and beverage -> Cafe -> Coffee Equipment.
        UUID verifiedEspressoId = insertBenchmark(
                activeChildId, "MARKET_PRICE", "Verified Espresso Kit", "Stung Treng",
                new BigDecimal("680.00"), new BigDecimal("1150.00"), "set", "pilot", freshDate
        );

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"topN\": 1}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks[0].id")
                        .value(verifiedEspressoId.toString()))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks[0].itemName")
                        .value("Verified Espresso Kit"));
    }

    @Test
    void reproducesCodexDuplicateBroadCategorySubcategoryAndNormalizedVariantInRealPostgres() throws Exception {
        User owner = seedEntrepreneur("en");
        String token = jwtService.generateToken(owner);

        UUID foodParentId = insertCategory(null, "Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ", "PRODUCT", true);
        UUID seafoodChildId = insertCategory(foodParentId, "Seafood", "គ្រឿងសមុទ្រ", "PRODUCT", true);
        insertBenchmark(
                seafoodChildId, "MARKET_PRICE", "Frozen shrimp", "Phnom Penh",
                new BigDecimal("8.50"), new BigDecimal("12.00"), "kg", "pilot", LocalDate.now().minusDays(2)
        );

        // I1: Exact Codex reproduction (category="Food and beverage", subcategory="Food and beverage").
        UUID exactProjectId = createProject(
                owner.getId(), "Phnom Penh Mobile Coffee Exact", "Phnom Penh",
                new BigDecimal("2500.00"), "Barista", "Launch mobile coffee cart",
                11.5564, 104.9282
        );
        ObjectNode exactCoffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        exactCoffee.put("category", "Food and beverage");
        exactCoffee.put("subcategory", "Food and beverage");
        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 1, List.of(exactCoffee)
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + exactProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"topN\": 1}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.localMarketDataMessage").value("Data unavailable"))
                .andExpect(jsonPath("$.data.assumptionLabel").value("SIMULATED_ASSUMPTIONS_ONLY"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(0))
                .andExpect(jsonPath("$.data.ideas.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].projectId").value(exactProjectId.toString()))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(0));

        List<AiBusinessIdea> exactSaved = ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(exactProjectId);
        assertThat(exactSaved).hasSize(1);
        assertThat(exactSaved.get(0).getProjectId()).isEqualTo(exactProjectId);
        assertThat(exactSaved.get(0).getAssumptionsJson().path("localDbBenchmarks")).isEmpty();
        assertThat(exactSaved.get(0).getAssumptionsJson().toString()).doesNotContain("Frozen shrimp");
        assertThat(exactSaved.get(0).getRisksJson().path("businessRiskSummary").path("overall_level").asString())
                .isEqualTo("MODERATE");
        assertThat(exactSaved.get(0).getRisksJson().path("topRisks").get(0).path("category").asString())
                .isEqualTo("competition_risk");

        // I2: Normalized duplicate ("Food & Beverage") in real PostgreSQL.
        UUID normalizedProjectId = createProject(
                owner.getId(), "Phnom Penh Mobile Coffee Ampersand", "Phnom Penh",
                new BigDecimal("2500.00"), "Barista", "Launch mobile coffee cart",
                11.5564, 104.9282
        );
        ObjectNode normalizedCoffee = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        normalizedCoffee.put("category", "Food and beverage");
        normalizedCoffee.put("subcategory", "Food & Beverage");
        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 1, List.of(normalizedCoffee)
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + normalizedProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"topN\": 1}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(0))
                .andExpect(jsonPath("$.data.ideas.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(0));

        List<AiBusinessIdea> normalizedSaved =
                ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(normalizedProjectId);
        assertThat(normalizedSaved).hasSize(1);
        assertThat(normalizedSaved.get(0).getAssumptionsJson().path("localDbBenchmarks")).isEmpty();
        assertThat(normalizedSaved.get(0).getAssumptionsJson().toString()).doesNotContain("Frozen shrimp");
    }

    @Test
    void preservesSpecificCafeBenchmarkAndIsolatesMultiIdeaBenchmarksWithDuplicateBroadSubcategoryInRealPostgres()
            throws Exception {
        User owner = seedEntrepreneur("en");
        String token = jwtService.generateToken(owner);
        LocalDate freshDate = LocalDate.now().minusDays(2);

        // Hierarchy: Food and beverage -> { Cafe -> Coffee Equipment, Seafood -> Frozen shrimp }.
        UUID foodParentId = insertCategory(null, "Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ", "PRODUCT", true);
        UUID cafeId = insertCategory(foodParentId, "Cafe", "កាហ្វេ", "PRODUCT", true);
        UUID coffeeEquipId = insertCategory(cafeId, "Coffee Equipment", "ឧបករណ៍កាហ្វេ", "PRODUCT", true);
        UUID seafoodId = insertCategory(foodParentId, "Seafood", "គ្រឿងសមុទ្រ", "PRODUCT", true);

        UUID coffeeBenchmarkId = insertBenchmark(
                coffeeEquipId, "MARKET_PRICE", "Commercial Coffee Grinder", "Phnom Penh",
                new BigDecimal("250.00"), new BigDecimal("420.00"), "set", "pilot", freshDate
        );
        insertBenchmark(
                seafoodId, "MARKET_PRICE", "Frozen shrimp", "Phnom Penh",
                new BigDecimal("8.50"), new BigDecimal("12.00"), "kg", "pilot", freshDate
        );

        // I3: Valid specific Cafe match + unrelated Seafood sibling together with duplicated broad subcategory.
        UUID singleProjectId = createProject(
                owner.getId(), "Phnom Penh Coffee Mixed Tree", "Phnom Penh",
                new BigDecimal("2500.00"), "Barista", "Launch coffee cart",
                11.5564, 104.9282
        );
        ObjectNode coffeeDup = FastApiV75TestFixtures.coffeeRecommendation(objectMapper);
        coffeeDup.put("category", "Food and beverage");
        coffeeDup.put("subcategory", "Food and beverage");
        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 1, List.of(coffeeDup)
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + singleProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"topN\": 1}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks[0].id")
                        .value(coffeeBenchmarkId.toString()))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks[0].itemName")
                        .value("Commercial Coffee Grinder"));

        List<AiBusinessIdea> singleSaved = ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(singleProjectId);
        assertThat(singleSaved).hasSize(1);
        assertThat(singleSaved.get(0).getAssumptionsJson().toString()).doesNotContain("Frozen shrimp");
        assertThat(singleSaved.get(0).getAssumptionsJson().path("localDbBenchmarks")).hasSize(1);

        // I4: Multiple recommendations under the same broad sector (both duplicating broad subcategory):
        //     Idea 0 (taxonomy_id=cafe) gets Commercial Coffee Grinder; Idea 1 (taxonomy_id=bakery) gets DATA_UNAVAILABLE.
        UUID multiProjectId = createProject(
                owner.getId(), "Phnom Penh Multi F&B Compare", "Phnom Penh",
                new BigDecimal("3000.00"), "Barista, Baking", "Compare F&B ideas",
                11.5564, 104.9282
        );
        ObjectNode bakeryDup = FastApiV75TestFixtures.recommendation(
                objectMapper,
                "street_bakery_stall",
                "bakery",
                "Street Bakery Stall",
                "តូបនំប៉័ងតាមផ្លូវ",
                "Food and beverage",
                "Food and beverage",
                81.0,
                1600.0,
                "Small street pastry stall",
                "Request oven quotes from 3 local suppliers"
        );
        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper, "RECOMMENDATIONS_AVAILABLE", 2, List.of(coffeeDup, bakeryDup)
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + multiProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"topN\": 2}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("PARTIALLY_AVAILABLE"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(1))
                .andExpect(jsonPath("$.data.ideas.length()").value(2))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localMarketDataStatus").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks[0].id")
                        .value(coffeeBenchmarkId.toString()))
                .andExpect(jsonPath("$.data.ideas[1].assumptions.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.ideas[1].assumptions.localMarketDataMessage").value("Data unavailable"))
                .andExpect(jsonPath("$.data.ideas[1].assumptions.localDbBenchmarks.length()").value(0));

        List<AiBusinessIdea> multiSaved = ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(multiProjectId);
        assertThat(multiSaved).hasSize(2);
        AiBusinessIdea savedCoffee = multiSaved.stream()
                .filter(i -> "Mobile Coffee Cart".equals(i.getTitle())).findFirst().orElseThrow();
        AiBusinessIdea savedBakery = multiSaved.stream()
                .filter(i -> "Street Bakery Stall".equals(i.getTitle())).findFirst().orElseThrow();
        assertThat(savedCoffee.getAssumptionsJson().path("localDbBenchmarks")).hasSize(1);
        assertThat(savedCoffee.getAssumptionsJson().toString()).doesNotContain("Frozen shrimp");
        assertThat(savedBakery.getAssumptionsJson().path("localDbBenchmarks")).isEmpty();
        assertThat(savedBakery.getAssumptionsJson().toString())
                .doesNotContain("Frozen shrimp")
                .doesNotContain("Commercial Coffee Grinder");
    }

    @Test
    void enforcesRealPostgreSqlBenchmarkRelevanceAcrossRegulatoryStaleProvinceAndMultiIdeaCases() throws Exception {
        User owner = seedEntrepreneur("en");
        String token = jwtService.generateToken(owner);

        UUID projectId = createProject(
                owner.getId(), "Kep Mixed Venture", "Kep",
                new BigDecimal("3000.00"), "Cooking, Sales", "Build steady income",
                10.4833, 104.3167
        );

        UUID foodCatId = insertCategory(null, "Food and beverage", "ម្ហូបអាហារ និងភេសជ្ជៈ", "PRODUCT", true);
        UUID cafeCatId = insertCategory(foodCatId, "Cafe", "កាហ្វេ", "PRODUCT", true);
        UUID unrelatedCatId = insertCategory(null, "Heavy Construction", "សំណង់ធំ", "SERVICE", true);
        LocalDate freshDate = LocalDate.now().minusDays(5);
        LocalDate staleDate = LocalDate.of(2020, 1, 1);

        // Case 1: Only irrelevant/stale/regulatory/wrong-province/uncategorized benchmarks -> DATA_UNAVAILABLE.
        insertBenchmark(null, "REGULATORY_FEE", "Unrelated fee", "Kep",
                new BigDecimal("10.00"), new BigDecimal("20.00"), "year", "GDT", staleDate);
        insertBenchmark(unrelatedCatId, "MARKET_PRICE", "Excavator rental", "Kep",
                new BigDecimal("200.00"), new BigDecimal("400.00"), "day", "pilot", freshDate);
        insertBenchmark(cafeCatId, "REGULATORY_FEE", "Cafe business registration fee", "Kep",
                new BigDecimal("35.00"), new BigDecimal("70.00"), "year", "CamDX/OBR", freshDate);
        insertBenchmark(cafeCatId, "MARKET_PRICE", "Historical 2020 coffee cart price", "Kep",
                new BigDecimal("400.00"), new BigDecimal("800.00"), "set", "pilot", staleDate);
        insertBenchmark(cafeCatId, "MARKET_PRICE", "Siem Reap coffee cart", "Siem Reap",
                new BigDecimal("500.00"), new BigDecimal("900.00"), "set", "pilot", freshDate);

        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "PARTIAL_RECOMMENDATIONS",
                3,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.localMarketDataMessage").value("Data unavailable"))
                .andExpect(jsonPath("$.data.assumptionLabel").value("SIMULATED_ASSUMPTIONS_ONLY"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(0))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(0))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.regulatoryFeeBenchmarks.length()").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.historicalBenchmarkReferences.length()").value(1));

        // Case 2: Add one fresh relevant Cafe MARKET_PRICE in Kep, return 2 ideas (Cafe + Retail) -> PARTIALLY_AVAILABLE.
        UUID freshCafeBenchmarkId = insertBenchmark(
                cafeCatId, "MARKET_PRICE", "Verified Kep Coffee Cart Kit", "Kep",
                new BigDecimal("600.00"), new BigDecimal("950.00"), "set", "pilot", freshDate
        );
        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "PARTIAL_RECOMMENDATIONS",
                3,
                List.of(
                        FastApiV75TestFixtures.coffeeRecommendation(objectMapper),
                        FastApiV75TestFixtures.clothingRecommendation(objectMapper)
                )
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("PARTIALLY_AVAILABLE"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(1))
                .andExpect(jsonPath("$.data.ideas.length()").value(2))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localMarketDataStatus").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks[0].id")
                        .value(freshCafeBenchmarkId.toString()))
                .andExpect(jsonPath("$.data.ideas[1].assumptions.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.ideas[1].assumptions.localMarketDataMessage").value("Data unavailable"))
                .andExpect(jsonPath("$.data.ideas[1].assumptions.localDbBenchmarks.length()").value(0));
    }

    @Test
    void rejectsStaleGenerationWith409WhenProjectInputsOrLanguageChangeDuringAiCallAndPersistsNothing() throws Exception {
        User owner = seedEntrepreneur("km");
        String token = jwtService.generateToken(owner);

        // 1. Budget changed during AI call -> 409 Conflict, 0 ideas saved.
        assertStaleMutationReturns409(owner, token, projectId -> projectService.updateMyProject(
                owner.getId(), projectId,
                new UpdateProjectRequest(null, null, new BigDecimal("1.00"), null, null, null, null, null, null, null)
        ));

        // 2. Province changed during AI call -> 409 Conflict, 0 ideas saved.
        assertStaleMutationReturns409(owner, token, projectId -> projectService.updateMyProject(
                owner.getId(), projectId,
                new UpdateProjectRequest(null, "Kampot", null, null, null, null, null, null, null, null)
        ));

        // 3. Skills changed during AI call -> 409 Conflict, 0 ideas saved.
        assertStaleMutationReturns409(owner, token, projectId -> projectService.updateMyProject(
                owner.getId(), projectId,
                new UpdateProjectRequest(null, null, null, "Different Skills", null, null, null, null, null, null)
        ));

        // 4. Goals changed during AI call -> 409 Conflict, 0 ideas saved.
        assertStaleMutationReturns409(owner, token, projectId -> projectService.updateMyProject(
                owner.getId(), projectId,
                new UpdateProjectRequest(null, null, null, null, "Different Goals", null, null, null, null, null)
        ));

        // 5. PostGIS coordinates changed during AI call -> 409 Conflict, 0 ideas saved.
        assertStaleMutationReturns409(owner, token, projectId -> projectService.updateMyProject(
                owner.getId(), projectId,
                new UpdateProjectRequest(null, null, null, null, null, null, null, 10.6104, 104.1814, false)
        ));

        // 6. User language preference changed during AI call -> 409 Conflict, 0 ideas saved.
        assertStaleMutationReturns409(owner, token, projectId -> newTx().executeWithoutResult(status ->
                jdbcTemplate.update("UPDATE public.users SET language_preference = 'en' WHERE id = ?", owner.getId())
        ));
        newTx().executeWithoutResult(status ->
                jdbcTemplate.update("UPDATE public.users SET language_preference = 'km' WHERE id = ?", owner.getId())
        );

        // 7. Project deleted during AI call -> 404 Not Found, 0 ideas saved.
        UUID deletedProjectId = createProject(
                owner.getId(), "Soon Deleted", "Phnom Penh", new BigDecimal("1000.00"),
                "Sales", "Goal", 11.5564, 104.9282
        );
        doAnswer(inv -> {
            projectService.deleteMyProject(owner.getId(), deletedProjectId);
            return FastApiV75TestFixtures.recommendResponse(
                    objectMapper,
                    "PARTIAL_RECOMMENDATIONS",
                    3,
                    List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
            );
        }).when(fastApiAiClient).recommendV75(any());
        mockMvc.perform(post("/api/v1/projects/" + deletedProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isNotFound());
        assertThat(ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(deletedProjectId)).isEmpty();

        // 8. Ownership changed mid-flight during AI call -> 403 Forbidden, 0 ideas saved.
        User otherOwner = seedEntrepreneur("en");
        UUID reassignedProjectId = createProject(
                owner.getId(), "Reassigned Project", "Phnom Penh", new BigDecimal("1000.00"),
                "Sales", "Goal", 11.5564, 104.9282
        );
        doAnswer(inv -> {
            newTx().executeWithoutResult(status -> jdbcTemplate.update(
                    "UPDATE public.business_projects SET entrepreneur_id = ? WHERE id = ?",
                    otherOwner.getId(), reassignedProjectId
            ));
            return FastApiV75TestFixtures.recommendResponse(
                    objectMapper,
                    "PARTIAL_RECOMMENDATIONS",
                    3,
                    List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
            );
        }).when(fastApiAiClient).recommendV75(any());
        mockMvc.perform(post("/api/v1/projects/" + reassignedProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isForbidden());
        assertThat(ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(reassignedProjectId)).isEmpty();
    }

    @Test
    void matchesCanonicalProvinceBenchmarksForKhmerProvinceAndDisclosesMissingWhenProvinceHasNoRows() throws Exception {
        User owner = seedEntrepreneur("km");
        String token = jwtService.generateToken(owner);

        // 1. Province with zero benchmarks in DB (Pailin) -> DATA_UNAVAILABLE and empty localDbBenchmarks.
        UUID emptyProvinceProjectId = createProject(
                owner.getId(), "Pailin Startup", "Pailin", new BigDecimal("1500.00"),
                "Sales", "Validate local demand", null, null
        );
        doReturn(FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "PARTIAL_RECOMMENDATIONS",
                3,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        )).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + emptyProvinceProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.localMarketDataMessage").value("Data unavailable"))
                .andExpect(jsonPath("$.data.assumptionLabel").value("SIMULATED_ASSUMPTIONS_ONLY"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(0))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks.length()").value(0));

        // 2. Khmer province alias ("កោះកុង") matches real PostgreSQL benchmark stored as canonical "Koh Kong"
        //    under specific category "Mobile Coffee Cart".
        UUID khmerProjectId = createProject(
                owner.getId(), "Koh Kong Coffee", "កោះកុង", new BigDecimal("2200.00"),
                "Barista", "Serve tourists", null, null
        );
        UUID directCatId = insertCategory(null, "Mobile Coffee Cart", "រទេះលក់កាហ្វេចល័ត", "PRODUCT", true);
        UUID kohKongBenchmarkId = insertBenchmark(
                directCatId, "MARKET_PRICE", "Coffee Grinder Set", "Koh Kong",
                new BigDecimal("180.00"), new BigDecimal("320.00"), "set", "pilot", LocalDate.now().minusDays(2)
        );

        mockMvc.perform(post("/api/v1/projects/" + khmerProjectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("AVAILABLE"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(1))
                .andExpect(jsonPath("$.data.ideas[0].assumptions.localDbBenchmarks[0].id")
                        .value(kohKongBenchmarkId.toString()));
    }

    @Test
    void rejectsR2R3R4R5AdversarialUpstreamPayloadsWith502AndZeroPersistenceAndSupportsValidEmptyWorkflows()
            throws Exception {
        User owner = seedEntrepreneur("km");
        String token = jwtService.generateToken(owner);
        UUID projectId = createProject(
                owner.getId(), "Adversarial Contract Project", "Phnom Penh", new BigDecimal("1500.00"),
                "Sales", "Validate market", 11.5564, 104.9282
        );

        // 1. Malformed empty JSON {} -> 502, 0 persisted.
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 3}", objectMapper.readTree("{}"));

        // 2. R2: Requested 3 ideas, returned 1 marked RECOMMENDATIONS_AVAILABLE -> 502, 0 persisted.
        ObjectNode r2Cardinality = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                3,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 3}", r2Cardinality);

        // 3. R3 Case A: Empty risk_assessment {} -> 502, 0 persisted.
        ObjectNode r3EmptyRisk = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                1,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
        ((ObjectNode) r3EmptyRisk.get("recommendations").get(0)).set("risk_assessment", objectMapper.createObjectNode());
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 1}", r3EmptyRisk);

        // 4. R3 Case B: Missing eligibility_status -> 502, 0 persisted.
        ObjectNode r3MissingElig = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                1,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
        ((ObjectNode) r3MissingElig.get("recommendations").get(0)).remove("eligibility_status");
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 1}", r3MissingElig);

        // 5. R4: unsupported_probability_claims = 0.9 -> 502, 0 persisted.
        ObjectNode r4Decimal = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                1,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
        ((ObjectNode) r4Decimal.get("stage_10_validation")).put("unsupported_probability_claims", 0.9);
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 1}", r4Decimal);

        // 6. R4: unsupported_probability_claims = 4294967296 -> 502, 0 persisted.
        ObjectNode r4Overflow = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                1,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
        ((ObjectNode) r4Overflow.get("stage_10_validation")).put("unsupported_probability_claims", 4294967296L);
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 1}", r4Overflow);

        // 7. R5: Empty empty_result_guidance {} -> 502, 0 persisted.
        ObjectNode r5EmptyGuidance = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        );
        r5EmptyGuidance.set("empty_result_guidance", objectMapper.createObjectNode());
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 3}", r5EmptyGuidance);

        // 8. Mixed batch (item 0 valid, item 1 has empty risk_assessment) -> 502, 0 persisted atomically.
        ObjectNode mixedBatch = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                2,
                List.of(
                        FastApiV75TestFixtures.coffeeRecommendation(objectMapper),
                        FastApiV75TestFixtures.clothingRecommendation(objectMapper)
                )
        );
        ((ObjectNode) mixedBatch.get("recommendations").get(1)).set("risk_assessment", objectMapper.createObjectNode());
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 2}", mixedBatch);

        // 9. Scientific breach (profitability_prediction_enabled=true) -> 502, 0 persisted.
        ObjectNode sciBreach = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                1,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
        sciBreach.put("profitability_prediction_enabled", true);
        assertAdversarialPayloadReturns502WithZeroSaves(projectId, token, "{\"topN\": 1}", sciBreach);

        // 10. All four legitimate empty-result workflows -> HTTP 200 OK, 0 persisted.
        for (String emptyStatus : List.of(
                "NO_AFFORDABLE_BUSINESS",
                "CLARIFICATION_REQUIRED",
                "CONSTRAINT_CONFLICT",
                "INSUFFICIENT_EVIDENCE"
        )) {
            doReturn(FastApiV75TestFixtures.recommendResponse(objectMapper, emptyStatus, 3, List.of()))
                    .when(fastApiAiClient).recommendV75(any());

            mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                            .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content("{\"topN\": 3}"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.data.recommendationStatus").value(emptyStatus))
                    .andExpect(jsonPath("$.data.profitabilityPredictionEnabled").value(false))
                    .andExpect(jsonPath("$.data.disclaimer").isNotEmpty())
                    .andExpect(jsonPath("$.data.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                    .andExpect(jsonPath("$.data.ideas.length()").value(0))
                    .andExpect(jsonPath("$.data.emptyResultGuidance.status").value(emptyStatus));
            assertThat(ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(projectId)).isEmpty();
        }
    }

    private void assertAdversarialPayloadReturns502WithZeroSaves(
            UUID projectId,
            String token,
            String requestBody,
            JsonNode badResponse
    ) throws Exception {
        doReturn(badResponse).when(fastApiAiClient).recommendV75(any());
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(requestBody))
                .andExpect(status().isBadGateway());
        assertThat(ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(projectId)).isEmpty();
    }

    private void assertStaleMutationReturns409(
            User owner,
            String token,
            java.util.function.Consumer<UUID> midFlightMutation
    ) throws Exception {
        UUID projectId = createProject(
                owner.getId(), "Snapshot Guard Project", "Phnom Penh", new BigDecimal("1000.00"),
                "Barista", "Launch shop", 11.5564, 104.9282
        );

        doAnswer(inv -> {
            assertThat(TransactionSynchronizationManager.isActualTransactionActive()).isFalse();
            midFlightMutation.accept(projectId);
            return FastApiV75TestFixtures.recommendResponse(
                    objectMapper,
                    "PARTIAL_RECOMMENDATIONS",
                    3,
                    List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
            );
        }).when(fastApiAiClient).recommendV75(any());

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.message")
                        .value("Project inputs changed during AI generation. Please generate recommendations again."));

        assertThat(ideaRepository.findAllByProjectIdOrderByCreatedAtDescIdDesc(projectId)).isEmpty();
    }

    private User seedEntrepreneur(String language) {
        String email = "gen-it-" + UUID.randomUUID().toString().substring(0, 8) + "@smartrobor.test";
        User saved = newTx().execute(status -> {
            User user = new User();
            user.setEmail(email);
            user.setPasswordHash(passwordEncoder.encode("Password123!"));
            user.setFullName("Generation IT User");
            user.setRole(UserRole.ENTREPRENEUR);
            user.setAccountStatus(AccountStatus.ACTIVE);
            user.setLanguagePreference(language);
            user.setCreatedAt(Instant.now());
            return userRepository.saveAndFlush(user);
        });
        assertThat(saved).isNotNull();
        createdUserIds.add(saved.getId());
        return saved;
    }

    private UUID createProject(
            UUID ownerId,
            String title,
            String province,
            BigDecimal budget,
            String skills,
            String goals,
            Double lat,
            Double lon
    ) {
        UUID id = newTx().execute(status -> projectService.createProject(
                ownerId,
                new CreateProjectRequest(title, EntryMode.NEW, province, budget, skills, goals, null, null, lat, lon)
        ).id());
        assertThat(id).isNotNull();
        createdProjectIds.add(id);
        return id;
    }

    private UUID insertCategory(UUID parentId, String nameEn, String nameKm, String listingType, boolean active) {
        UUID id = UUID.randomUUID();
        newTx().executeWithoutResult(status -> jdbcTemplate.update(
                "INSERT INTO public.product_categories (id, parent_id, name_en, name_km, listing_type, is_active) "
                        + "VALUES (?, ?, ?, ?, ?, ?)",
                id, parentId, nameEn, nameKm, listingType, active
        ));
        createdCategoryIds.add(id);
        return id;
    }

    private UUID insertBenchmark(
            UUID categoryId,
            String benchmarkType,
            String itemName,
            String province,
            BigDecimal minCost,
            BigDecimal maxCost,
            String unitLabel,
            String sourceOrg,
            LocalDate lastVerifiedAt
    ) {
        UUID id = UUID.randomUUID();
        newTx().executeWithoutResult(status -> jdbcTemplate.update(
                "INSERT INTO public.market_benchmarks "
                        + "(id, category_id, benchmark_type, item_name, province, min_cost_usd, max_cost_usd, "
                        + "unit_label, source_org, last_verified_at) "
                        + "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                id, categoryId, benchmarkType, itemName, province, minCost, maxCost,
                unitLabel, sourceOrg, Date.valueOf(lastVerifiedAt)
        ));
        createdBenchmarkIds.add(id);
        return id;
    }

    private TransactionTemplate newTx() {
        TransactionTemplate tx = new TransactionTemplate(transactionManager);
        tx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        return tx;
    }
}
