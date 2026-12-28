package com.smartrobor.backend.planning.idea.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.ai.validation.FastApiV75ResponseValidator;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.planning.idea.dto.GenerateBusinessIdeasRequest;
import com.smartrobor.backend.planning.idea.dto.GenerateBusinessIdeasResponse;
import com.smartrobor.backend.planning.idea.dto.LocalBenchmarkCitation;
import com.smartrobor.backend.planning.idea.model.AiBusinessIdea;
import com.smartrobor.backend.planning.idea.repository.AiBusinessIdeaRepository;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository;
import com.smartrobor.backend.planning.idea.repository.LocalBenchmarkSnapshotRepository.ProvincialBenchmarkRow;
import com.smartrobor.backend.planning.project.model.BusinessProject;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.planning.project.repository.BusinessProjectRepository;
import com.smartrobor.backend.planning.project.repository.ProjectCoordinatesProjection;
import com.smartrobor.backend.support.FastApiV75TestFixtures;
import java.math.BigDecimal;
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.TransactionStatus;
import org.springframework.transaction.support.SimpleTransactionStatus;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.node.ObjectNode;

@ExtendWith(MockitoExtension.class)
class AiIdeaGenerationServiceTest {

    private static final Clock FIXED_CLOCK = Clock.fixed(Instant.parse("2026-12-28T00:00:00Z"), ZoneOffset.UTC);

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Mock
    private BusinessProjectRepository projectRepository;

    @Mock
    private AiBusinessIdeaRepository ideaRepository;

    @Mock
    private UserRepository userRepository;

    @Mock
    private LocalBenchmarkSnapshotRepository benchmarkSnapshotRepository;

    @Mock
    private FastApiAiClient aiClient;

    private AiIdeaGenerationService generationService;

    @BeforeEach
    void setUp() {
        PlatformTransactionManager noopTxManager = new PlatformTransactionManager() {
            @Override
            public TransactionStatus getTransaction(TransactionDefinition definition) {
                return new SimpleTransactionStatus();
            }

            @Override
            public void commit(TransactionStatus status) {
            }

            @Override
            public void rollback(TransactionStatus status) {
            }
        };

        AiServiceProperties aiServiceProperties = new AiServiceProperties();
        aiServiceProperties.setBenchmarkMaxAgeDays(365);

        generationService = new AiIdeaGenerationService(
                projectRepository,
                ideaRepository,
                userRepository,
                benchmarkSnapshotRepository,
                aiClient,
                new FastApiV75ResponseValidator(),
                aiServiceProperties,
                objectMapper,
                noopTxManager,
                FIXED_CLOCK
        );
    }

    @Test
    void generatesIdeasFromDatabaseProfileAndPersistsRelevantBenchmarksAndRisks() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, new BigDecimal("2500.00"), "Phnom Penh");
        project.setSkills("Barista, Customer service; Marketing");
        project.setGoals("Break even in 6 months\nBuild loyal customers");

        User owner = buildOwner(ownerId, "km");
        // Specific taxonomy match: Food and beverage -> Cafe (matches taxonomy_id='cafe') -> Coffee Equipment.
        ProvincialBenchmarkRow matchingBenchmark = benchmarkRow(
                "MARKET_PRICE",
                "Coffee Equipment",
                "ឧបករណ៍កាហ្វេ",
                true,
                List.of("Food and beverage", "Cafe", "Coffee Equipment", "ឧបករណ៍កាហ្វេ"),
                "Espresso machine starter kit",
                "Phnom Penh",
                "650.00",
                "1200.00",
                "pilot",
                LocalDate.of(2026, 12, 1)
        );

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(userRepository.findById(ownerId)).thenReturn(Optional.of(owner));
        when(projectRepository.findCoordinatesByProjectId(projectId))
                .thenReturn(Optional.of(coords(projectId, 11.5564, 104.9282)));
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(benchmarkSnapshotRepository.findByProvinceWithCategory("Phnom Penh", "Phnom Penh"))
                .thenReturn(List.of(matchingBenchmark));
        when(aiClient.recommendV75(any(FastApiRecommendRequest.class))).thenReturn(
                FastApiV75TestFixtures.recommendResponse(
                        objectMapper,
                        "PARTIAL_RECOMMENDATIONS",
                        3,
                        List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
                )
        );
        stubIdeaSave();

        GenerateBusinessIdeasResponse result = generationService.generateAndSaveIdeas(
                ownerId,
                projectId,
                new GenerateBusinessIdeasRequest(
                        3, new BigDecimal("500.00"), "mobile", "full_time", 45.0, "medium",
                        List.of("mobile", "physical"), null, null, null, false
                )
        );

        ArgumentCaptor<FastApiRecommendRequest> reqCaptor = ArgumentCaptor.forClass(FastApiRecommendRequest.class);
        verify(aiClient).recommendV75(reqCaptor.capture());
        FastApiRecommendRequest sent = reqCaptor.getValue();
        assertThat(sent.topN()).isEqualTo(3);
        assertThat(sent.profile().province()).isEqualTo("Phnom Penh");
        assertThat(sent.profile().latitude()).isEqualTo(11.5564);
        assertThat(sent.profile().longitude()).isEqualTo(104.9282);
        assertThat(sent.profile().investmentBudget()).isEqualTo(2500.0);
        assertThat(sent.profile().emergencyReserve()).isEqualTo(500.0);
        assertThat(sent.profile().riskTolerance()).isEqualTo("moderate");
        assertThat(sent.profile().skills()).containsExactly("Barista", "Customer service", "Marketing");
        assertThat(sent.profile().goals()).containsExactly("Break even in 6 months", "Build loyal customers");

        // Verify strict serialized JSON has only snake_case FastAPI keys and omits null optional properties.
        JsonNode serialized = objectMapper.valueToTree(sent);
        assertThat(serialized.has("top_n")).isTrue();
        assertThat(serialized.has("include_rag_evidence")).isTrue();
        assertThat(serialized.has("topN")).isFalse();
        assertThat(serialized.path("profile").has("preferred_language")).isTrue();
        assertThat(serialized.path("profile").has("investment_budget")).isTrue();
        assertThat(serialized.path("profile").has("emergency_reserve")).isTrue();
        assertThat(serialized.path("profile").has("preferred_categories")).isFalse();
        assertThat(serialized.path("profile").has("existing_equipment")).isFalse();

        assertThat(result.recommendationStatus()).isEqualTo("PARTIAL_RECOMMENDATIONS");
        assertThat(result.profitabilityPredictionEnabled()).isFalse();
        assertThat(result.disclaimer()).contains("NOT probabilities");
        assertThat(result.localMarketDataStatus()).isEqualTo("AVAILABLE");
        assertThat(result.assumptionLabel()).isEqualTo("VERIFIED_LOCAL_BENCHMARKS_AND_SIMULATED_MODEL_ESTIMATES");
        assertThat(result.localBenchmarksCount()).isEqualTo(1);
        assertThat(result.ideas()).hasSize(1);
        assertThat(result.ideas().get(0).title()).isEqualTo("រទេះលក់កាហ្វេចល័ត");
        assertThat(result.ideas().get(0).assumptions().path("suitabilityIsProbability").asBoolean()).isFalse();
        assertThat(result.ideas().get(0).assumptions().path("profitabilityPredictionEnabled").asBoolean()).isFalse();
        assertThat(result.ideas().get(0).assumptions().path("suitabilityDisclaimer").asString()).isNotBlank();
        assertThat(result.ideas().get(0).assumptions().path("localMarketDataStatus").asString()).isEqualTo("AVAILABLE");
        assertThat(result.ideas().get(0).assumptions().path("localDbBenchmarks").get(0).path("sourceOrg").asString())
                .isEqualTo("pilot");
        assertThat(result.ideas().get(0).risks().path("topRisks").get(0).path("level").asString()).isEqualTo("HIGH");
    }

    @Test
    void acceptsKhmerProvinceAliasAndMaxValidAiBudget() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, new BigDecimal("100000000000.00"), "ភ្នំពេញ");

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(userRepository.findById(ownerId)).thenReturn(Optional.of(buildOwner(ownerId, "km")));
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.empty());
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(benchmarkSnapshotRepository.findByProvinceWithCategory("ភ្នំពេញ", "Phnom Penh")).thenReturn(List.of());
        when(aiClient.recommendV75(any())).thenReturn(
                FastApiV75TestFixtures.recommendResponse(
                        objectMapper,
                        "PARTIAL_RECOMMENDATIONS",
                        3,
                        List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
                )
        );
        stubIdeaSave();

        GenerateBusinessIdeasResponse result = generationService.generateAndSaveIdeas(ownerId, projectId, null);

        ArgumentCaptor<FastApiRecommendRequest> reqCaptor = ArgumentCaptor.forClass(FastApiRecommendRequest.class);
        verify(aiClient).recommendV75(reqCaptor.capture());
        assertThat(reqCaptor.getValue().profile().province()).isEqualTo("ភ្នំពេញ");
        assertThat(reqCaptor.getValue().profile().investmentBudget()).isEqualTo(100_000_000_000.0);
        assertThat(result.ideas()).hasSize(1);
    }

    @Test
    void flagsDataUnavailableWhenLocalBenchmarksMissingOrSiblingOrRegulatoryOrStale() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, new BigDecimal("1800.00"), "Kampot");

        // Unrelated sibling under shared parent (R1 frozen shrimp) + uncategorized old fee + regulatory fee + stale price.
        ProvincialBenchmarkRow unrelatedSiblingShrimp = benchmarkRow(
                "MARKET_PRICE", "Seafood", "គ្រឿងសមុទ្រ", true,
                List.of("Food and beverage", "Seafood", "គ្រឿងសមុទ្រ"), "Frozen shrimp", "Kampot",
                "8.50", "12.00", "pilot", LocalDate.of(2026, 12, 20)
        );
        ProvincialBenchmarkRow unrelatedOldFee = new ProvincialBenchmarkRow(
                new LocalBenchmarkCitation(
                        UUID.randomUUID(), null, null, null, "REGULATORY_FEE",
                        "Unrelated fee", "Kampot", new BigDecimal("25.00"), new BigDecimal("50.00"),
                        "year", "GDT", LocalDate.of(2020, 1, 1)
                ),
                false,
                List.of()
        );
        ProvincialBenchmarkRow matchingFreshFee = benchmarkRow(
                "REGULATORY_FEE", "Cafe", "កាហ្វេ", true,
                List.of("Food and beverage", "Cafe"), "Cafe hygiene permit", "Kampot",
                "30.00", "60.00", "MISTI", LocalDate.of(2026, 11, 15)
        );
        ProvincialBenchmarkRow matchingHistoricalPrice = benchmarkRow(
                "MARKET_PRICE", "Cafe", "កាហ្វេ", true,
                List.of("Food and beverage", "Cafe"), "Old coffee grinder", "Kampot",
                "120.00", "200.00", "pilot", LocalDate.of(2020, 1, 1)
        );

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(userRepository.findById(ownerId)).thenReturn(Optional.empty());
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.empty());
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(benchmarkSnapshotRepository.findByProvinceWithCategory("Kampot", "Kampot"))
                .thenReturn(List.of(unrelatedSiblingShrimp, unrelatedOldFee, matchingFreshFee, matchingHistoricalPrice));
        when(aiClient.recommendV75(any())).thenReturn(
                FastApiV75TestFixtures.recommendResponse(
                        objectMapper,
                        "PARTIAL_RECOMMENDATIONS",
                        3,
                        List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
                )
        );
        stubIdeaSave();

        GenerateBusinessIdeasResponse result = generationService.generateAndSaveIdeas(ownerId, projectId, null);

        assertThat(result.localMarketDataStatus()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(result.localMarketDataMessage()).isEqualTo("Data unavailable");
        assertThat(result.assumptionLabel()).isEqualTo("SIMULATED_ASSUMPTIONS_ONLY");
        assertThat(result.localBenchmarksCount()).isZero();
        assertThat(result.verificationGuidance()).anyMatch(g -> g.contains("Data unavailable"));

        JsonNode savedAssumptions = result.ideas().get(0).assumptions();
        assertThat(savedAssumptions.path("localMarketDataStatus").asString()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(savedAssumptions.path("localMarketDataMessage").asString()).isEqualTo("Data unavailable");
        assertThat(savedAssumptions.path("assumptionLabel").asString()).isEqualTo("SIMULATED_ASSUMPTIONS_ONLY");
        assertThat(savedAssumptions.path("localDbBenchmarks").isArray()).isTrue();
        assertThat(savedAssumptions.path("localDbBenchmarks").size()).isZero();
        assertThat(savedAssumptions.path("regulatoryFeeBenchmarks").size()).isEqualTo(1);
        assertThat(savedAssumptions.path("historicalBenchmarkReferences").size()).isEqualTo(1);
        assertThat(savedAssumptions.has("broadSectorContextBenchmarks")).isFalse();
    }

    @Test
    void evaluatesPerIdeaBenchmarkRelevanceIndependentlyAcrossMultipleRecommendations() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, new BigDecimal("2500.00"), "Phnom Penh");

        ProvincialBenchmarkRow cafeBenchmark = benchmarkRow(
                "MARKET_PRICE", "Cafe", "កាហ្វេ", true,
                List.of("Food and beverage", "Cafe"), "Coffee brewer", "Phnom Penh",
                "200.00", "450.00", "pilot", LocalDate.of(2026, 12, 10)
        );

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(userRepository.findById(ownerId)).thenReturn(Optional.of(buildOwner(ownerId, "en")));
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.empty());
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(benchmarkSnapshotRepository.findByProvinceWithCategory("Phnom Penh", "Phnom Penh"))
                .thenReturn(List.of(cafeBenchmark));
        when(aiClient.recommendV75(any())).thenReturn(
                FastApiV75TestFixtures.recommendResponse(
                        objectMapper,
                        "PARTIAL_RECOMMENDATIONS",
                        3,
                        List.of(
                                FastApiV75TestFixtures.coffeeRecommendation(objectMapper),
                                FastApiV75TestFixtures.clothingRecommendation(objectMapper)
                        )
                )
        );
        stubIdeaSave();

        GenerateBusinessIdeasResponse result = generationService.generateAndSaveIdeas(ownerId, projectId, null);

        assertThat(result.localMarketDataStatus()).isEqualTo("PARTIALLY_AVAILABLE");
        assertThat(result.localBenchmarksCount()).isEqualTo(1);
        assertThat(result.ideas()).hasSize(2);

        // Idea 1 (Cafe taxonomy) gets its matching benchmark.
        assertThat(result.ideas().get(0).assumptions().path("localMarketDataStatus").asString()).isEqualTo("AVAILABLE");
        assertThat(result.ideas().get(0).assumptions().path("localDbBenchmarks").size()).isEqualTo(1);

        // Idea 2 (Retail / clothes) does NOT inherit the cafe benchmark and discloses Data unavailable.
        assertThat(result.ideas().get(1).assumptions().path("localMarketDataStatus").asString())
                .isEqualTo("DATA_UNAVAILABLE");
        assertThat(result.ideas().get(1).assumptions().path("localMarketDataMessage").asString())
                .isEqualTo("Data unavailable");
        assertThat(result.ideas().get(1).assumptions().path("localDbBenchmarks").size()).isZero();
    }

    @Test
    void omitsOutOfCambodiaCoordinatesAndPreservesValidEmptyResultDisclosure() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, new BigDecimal("1500.00"), "Siem Reap");

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(userRepository.findById(ownerId)).thenReturn(Optional.empty());
        when(projectRepository.findCoordinatesByProjectId(projectId))
                .thenReturn(Optional.of(coords(projectId, -90.0, 180.0)));
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(benchmarkSnapshotRepository.findByProvinceWithCategory("Siem Reap", "Siem Reap")).thenReturn(List.of());
        when(aiClient.recommendV75(any())).thenReturn(
                FastApiV75TestFixtures.recommendResponse(objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of())
        );

        GenerateBusinessIdeasResponse response = generationService.generateAndSaveIdeas(ownerId, projectId, null);

        ArgumentCaptor<FastApiRecommendRequest> reqCaptor = ArgumentCaptor.forClass(FastApiRecommendRequest.class);
        verify(aiClient).recommendV75(reqCaptor.capture());
        assertThat(reqCaptor.getValue().profile().latitude()).isNull();
        assertThat(reqCaptor.getValue().profile().longitude()).isNull();
        assertThat(response.ideas()).isEmpty();
        assertThat(response.recommendationStatus()).isEqualTo("NO_AFFORDABLE_BUSINESS");
        assertThat(response.profitabilityPredictionEnabled()).isFalse();
        assertThat(response.disclaimer()).isNotBlank();
        assertThat(response.localMarketDataStatus()).isEqualTo("DATA_UNAVAILABLE");
        assertThat(response.emptyResultGuidance().path("status").asString()).isEqualTo("NO_AFFORDABLE_BUSINESS");
        verify(ideaRepository, never()).saveAllAndFlush(anyList());
    }

    @Test
    void rejectsScientificInvariantViolationsWith502AndPersistsNothing() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, new BigDecimal("2500.00"), "Phnom Penh");

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(userRepository.findById(ownerId)).thenReturn(Optional.of(buildOwner(ownerId, "en")));
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.empty());

        ObjectNode topProfitTrue = singleValidResponse();
        topProfitTrue.put("profitability_prediction_enabled", true);

        ObjectNode recProfitTrue = singleValidResponse();
        ((ObjectNode) recProfitTrue.get("recommendations").get(0)).put("profitability_prediction_enabled", true);

        ObjectNode suitIsProb = singleValidResponse();
        ((ObjectNode) suitIsProb.get("recommendations").get(0)).put("suitability_is_probability", true);

        ObjectNode nonNullPred = singleValidResponse();
        ((ObjectNode) nonNullPred.get("recommendations").get(0)).put("predicted_profitability", 0.88);

        ObjectNode missingDisclaimer = singleValidResponse();
        missingDisclaimer.remove("disclaimer");

        ObjectNode blankDisclaimer = singleValidResponse();
        blankDisclaimer.put("disclaimer", "   ");

        ObjectNode blankSuitDisclaimer = singleValidResponse();
        ((ObjectNode) blankSuitDisclaimer.get("recommendations").get(0)).put("suitability_disclaimer", "  ");

        ObjectNode stringBool = singleValidResponse();
        stringBool.put("profitability_prediction_enabled", "false");

        ObjectNode decimalClaims = singleValidResponse();
        ((ObjectNode) decimalClaims.get("stage_10_validation")).put("unsupported_probability_claims", 0.9);

        GenerateBusinessIdeasRequest top1 = new GenerateBusinessIdeasRequest(
                1, null, null, null, null, null, null, null, null, null, false
        );
        for (ObjectNode invalid : List.of(
                topProfitTrue, recProfitTrue, suitIsProb, nonNullPred,
                missingDisclaimer, blankDisclaimer, blankSuitDisclaimer, stringBool, decimalClaims
        )) {
            when(aiClient.recommendV75(any())).thenReturn(invalid);
            assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, top1))
                    .isInstanceOf(BadGatewayException.class);
        }

        verify(ideaRepository, never()).saveAllAndFlush(anyList());
    }

    @Test
    void rejectsMalformedResponsesAtomicallyAndSupportsLocalizedNameFallback() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();
        BusinessProject project = buildProject(projectId, ownerId, new BigDecimal("2500.00"), "Phnom Penh");

        when(projectRepository.findById(projectId)).thenReturn(Optional.of(project));
        when(userRepository.findById(ownerId)).thenReturn(Optional.of(buildOwner(ownerId, "km")));
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.empty());

        ObjectNode missingNames = singleValidResponse();
        ((ObjectNode) missingNames.get("recommendations").get(0)).remove("business_name");
        ((ObjectNode) missingNames.get("recommendations").get(0)).remove("business_name_km");

        ObjectNode mixedInvalid = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                2,
                List.of(
                        FastApiV75TestFixtures.coffeeRecommendation(objectMapper),
                        FastApiV75TestFixtures.clothingRecommendation(objectMapper)
                )
        );
        ((ObjectNode) mixedInvalid.get("recommendations").get(1)).set("risk_assessment", objectMapper.createObjectNode());

        ObjectNode tooManyForTop1 = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                2,
                List.of(
                        FastApiV75TestFixtures.coffeeRecommendation(objectMapper),
                        FastApiV75TestFixtures.clothingRecommendation(objectMapper)
                )
        );

        ObjectNode emptyGuidance = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 1, List.of()
        );
        emptyGuidance.set("empty_result_guidance", objectMapper.createObjectNode());

        List<JsonNode> malformedPayloads = List.of(
                objectMapper.readTree("{}"),
                objectMapper.readTree("[]"),
                missingNames,
                mixedInvalid,
                tooManyForTop1,
                emptyGuidance
        );

        GenerateBusinessIdeasRequest top1 = new GenerateBusinessIdeasRequest(
                1, null, null, null, null, null, null, null, null, null, false
        );
        for (JsonNode bad : malformedPayloads) {
            when(aiClient.recommendV75(any())).thenReturn(bad);
            assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, top1))
                    .isInstanceOf(BadGatewayException.class);
        }

        when(aiClient.recommendV75(any())).thenReturn(null);
        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, top1))
                .isInstanceOf(BadGatewayException.class);
        verify(ideaRepository, never()).saveAllAndFlush(anyList());

        // Legitimate localized fallback: only EN business_name present while user prefers KM -> falls back to EN cleanly.
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(benchmarkSnapshotRepository.findByProvinceWithCategory("Phnom Penh", "Phnom Penh")).thenReturn(List.of());
        ObjectNode enOnly = singleValidResponse();
        ((ObjectNode) enOnly.get("recommendations").get(0)).remove("business_name_km");
        when(aiClient.recommendV75(any())).thenReturn(enOnly);
        stubIdeaSave();

        GenerateBusinessIdeasResponse fallbackResult = generationService.generateAndSaveIdeas(ownerId, projectId, top1);
        assertThat(fallbackResult.ideas()).hasSize(1);
        assertThat(fallbackResult.ideas().get(0).title()).isEqualTo("Mobile Coffee Cart");
    }

    @Test
    void detectsStaleProjectSnapshotInPhase3WithoutFalsePositiveOnEquivalentBigDecimalScales() {
        UUID ownerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();

        // 1. Equivalent BigDecimal scale (1000.0 vs 1000.00) must NOT cause false 409 conflict.
        BusinessProject phase1Scale = buildProject(projectId, ownerId, new BigDecimal("1000.0"), "Phnom Penh");
        BusinessProject phase3Scale = buildProject(projectId, ownerId, new BigDecimal("1000.00"), "Phnom Penh");

        when(projectRepository.findById(projectId))
                .thenReturn(Optional.of(phase1Scale))
                .thenReturn(Optional.of(phase3Scale));
        when(userRepository.findById(ownerId)).thenReturn(Optional.of(buildOwner(ownerId, "km")));
        when(projectRepository.findCoordinatesByProjectId(projectId)).thenReturn(Optional.empty());
        when(projectRepository.lockOwnedProjectRowForUpdate(projectId, ownerId)).thenReturn(true);
        when(benchmarkSnapshotRepository.findByProvinceWithCategory("Phnom Penh", "Phnom Penh")).thenReturn(List.of());
        when(aiClient.recommendV75(any())).thenReturn(
                FastApiV75TestFixtures.recommendResponse(
                        objectMapper,
                        "PARTIAL_RECOMMENDATIONS",
                        3,
                        List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
                )
        );
        stubIdeaSave();

        GenerateBusinessIdeasResponse ok = generationService.generateAndSaveIdeas(ownerId, projectId, null);
        assertThat(ok.ideas()).hasSize(1);

        // 2. Budget & province changed during Phase 2 -> HTTP 409 Conflict with zero persistence.
        BusinessProject before = buildProject(projectId, ownerId, new BigDecimal("1000.00"), "Phnom Penh");
        BusinessProject mutated = buildProject(projectId, ownerId, new BigDecimal("1.00"), "Kampot");
        when(projectRepository.findById(projectId))
                .thenReturn(Optional.of(before))
                .thenReturn(Optional.of(mutated));

        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, null))
                .isInstanceOf(ConflictException.class)
                .hasMessageContaining("Project inputs changed during AI generation");
    }

    @Test
    void enforcesFastApiInputValidationBoundariesLocallyWithoutCallingAiClient() {
        UUID ownerId = UUID.randomUUID();
        UUID otherOwnerId = UUID.randomUUID();
        UUID projectId = UUID.randomUUID();

        BusinessProject noBudget = buildProject(projectId, ownerId, null, "Phnom Penh");
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(noBudget));
        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, null))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("budgetAmount");
        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(otherOwnerId, projectId, null))
                .isInstanceOf(ForbiddenException.class);

        BusinessProject longProvince = buildProject(projectId, ownerId, new BigDecimal("1000.00"), "P".repeat(81));
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(longProvince));
        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, null))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("80");

        BusinessProject badProvince = buildProject(projectId, ownerId, new BigDecimal("1000.00"), "Atlantis");
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(badProvince));
        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, null))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Unsupported Cambodian province");

        BusinessProject hugeBudget = buildProject(projectId, ownerId, new BigDecimal("100000000000.01"), "Phnom Penh");
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(hugeBudget));
        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, null))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("100000000000");

        BusinessProject tooManySkills = buildProject(projectId, ownerId, new BigDecimal("1000.00"), "Phnom Penh");
        tooManySkills.setSkills(IntStream.rangeClosed(1, 41).mapToObj(i -> "skill" + i).collect(Collectors.joining(",")));
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(tooManySkills));
        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(ownerId, projectId, null))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("40");

        BusinessProject validProject = buildProject(projectId, ownerId, new BigDecimal("1000.00"), "Phnom Penh");
        when(projectRepository.findById(projectId)).thenReturn(Optional.of(validProject));

        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(
                ownerId, projectId,
                new GenerateBusinessIdeasRequest(3, new BigDecimal("-1.00"), null, null, null, null, null, null, null, null, null)
        )).isInstanceOf(BadRequestException.class);

        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(
                ownerId, projectId,
                new GenerateBusinessIdeasRequest(3, new BigDecimal("1200.00"), null, null, null, null, null, null, null, null, null)
        )).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Emergency reserve");

        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(
                ownerId, projectId,
                new GenerateBusinessIdeasRequest(3, null, null, null, 120.0, null, null, null, null, null, null)
        )).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("availableHoursPerWeek");

        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(
                ownerId, projectId,
                new GenerateBusinessIdeasRequest(3, null, null, null, null, null, List.of("space_station"), null, null, null, null)
        )).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("businessModes");

        assertThatThrownBy(() -> generationService.generateAndSaveIdeas(
                ownerId, projectId,
                new GenerateBusinessIdeasRequest(4, null, null, null, null, null, null, null, null, null, null)
        )).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("topN");

        verify(aiClient, never()).recommendV75(any());
    }

    private ObjectNode singleValidResponse() {
        return FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                1,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
    }

    private void stubIdeaSave() {
        when(ideaRepository.saveAllAndFlush(anyList())).thenAnswer(inv -> {
            List<AiBusinessIdea> items = inv.getArgument(0);
            for (AiBusinessIdea item : items) {
                item.setId(UUID.randomUUID());
                item.setCreatedAt(Instant.now(FIXED_CLOCK));
            }
            return items;
        });
    }

    private ProvincialBenchmarkRow benchmarkRow(
            String type,
            String categoryEn,
            String categoryKm,
            boolean active,
            List<String> lineage,
            String itemName,
            String province,
            String minUsd,
            String maxUsd,
            String sourceOrg,
            LocalDate verifiedAt
    ) {
        return new ProvincialBenchmarkRow(
                new LocalBenchmarkCitation(
                        UUID.randomUUID(),
                        UUID.randomUUID(),
                        categoryEn,
                        categoryKm,
                        type,
                        itemName,
                        province,
                        new BigDecimal(minUsd),
                        new BigDecimal(maxUsd),
                        "set",
                        sourceOrg,
                        verifiedAt
                ),
                active,
                lineage
        );
    }

    private User buildOwner(UUID ownerId, String language) {
        User owner = new User();
        owner.setId(ownerId);
        owner.setRole(UserRole.ENTREPRENEUR);
        owner.setAccountStatus(AccountStatus.ACTIVE);
        owner.setLanguagePreference(language);
        return owner;
    }

    private BusinessProject buildProject(UUID projectId, UUID ownerId, BigDecimal budget, String province) {
        BusinessProject project = new BusinessProject();
        project.setId(projectId);
        project.setEntrepreneurId(ownerId);
        project.setTitle("Test Venture");
        project.setProvince(province);
        project.setBudgetAmount(budget);
        project.setCurrency("USD");
        project.setEntryMode(EntryMode.NEW);
        project.setStatus(ProjectStatus.DRAFT);
        project.setCreatedAt(Instant.now(FIXED_CLOCK));
        return project;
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
