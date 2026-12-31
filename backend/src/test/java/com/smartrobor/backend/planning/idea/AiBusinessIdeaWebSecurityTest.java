package com.smartrobor.backend.planning.idea;

import static org.hamcrest.Matchers.nullValue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.controller.AiHealthController;
import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.config.CorsProperties;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.GlobalExceptionHandler;
import com.smartrobor.backend.planning.idea.controller.AiBusinessIdeaController;
import com.smartrobor.backend.planning.idea.dto.BusinessIdeaResponse;
import com.smartrobor.backend.planning.idea.dto.GenerateBusinessIdeasResponse;
import com.smartrobor.backend.planning.idea.service.AiBusinessIdeaService;
import com.smartrobor.backend.planning.idea.service.AiIdeaGenerationService;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.security.JwtAuthenticationFilter;
import com.smartrobor.backend.security.JwtProperties;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.security.RestAccessDeniedHandler;
import com.smartrobor.backend.security.RestAuthenticationEntryPoint;
import com.smartrobor.backend.security.SecurityConfig;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import tools.jackson.databind.ObjectMapper;

/**
 * Fast Web/Security slice tests verifying RBAC, live account status, validation, and JSON envelopes
 * for SP1-05 AI business idea endpoints without requiring a live database.
 */
@WebMvcTest(controllers = {AiBusinessIdeaController.class, AiHealthController.class})
@Import({
        SecurityConfig.class,
        JwtService.class,
        JwtAuthenticationFilter.class,
        RestAuthenticationEntryPoint.class,
        RestAccessDeniedHandler.class,
        GlobalExceptionHandler.class,
        AiBusinessIdeaWebSecurityTest.TestPropsConfig.class
})
@TestPropertySource(properties = {
        "app.jwt.secret=test-smartrobor-jwt-secret-key-at-least-32-bytes",
        "app.jwt.issuer=smartrobor-backend",
        "app.jwt.expiration-ms=60000",
        "app.cors.allowed-origins=http://localhost:5173"
})
class AiBusinessIdeaWebSecurityTest {

    @EnableConfigurationProperties({JwtProperties.class, CorsProperties.class})
    static class TestPropsConfig {
    }

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private JwtService jwtService;

    @MockitoBean
    private UserRepository userRepository;

    @MockitoBean
    private AiBusinessIdeaService ideaService;

    @MockitoBean
    private AiIdeaGenerationService ideaGenerationService;

    @MockitoBean
    private FastApiAiClient fastApiAiClient;

    @Test
    void rejectsUnauthenticatedRequestsWith401Json() throws Exception {
        UUID projectId = UUID.randomUUID();

        mockMvc.perform(get("/api/v1/projects/" + projectId + "/ideas"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401));

        mockMvc.perform(put("/api/v1/projects/" + projectId + "/selected-idea")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + UUID.randomUUID() + "\"}"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401));
    }

    @Test
    void allowsProviderOwnIdeaEndpointsPerFr01AndBlocksAdminAndCrossOwnerWith403() throws Exception {
        UUID projectId = UUID.randomUUID();
        UUID otherProjectId = UUID.randomUUID();
        User provider = buildUser(UserRole.PROVIDER, AccountStatus.ACTIVE);
        User admin = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        when(userRepository.findById(provider.getId())).thenReturn(Optional.of(provider));
        when(userRepository.findById(admin.getId())).thenReturn(Optional.of(admin));
        when(ideaService.listProjectIdeas(provider.getId(), projectId)).thenReturn(List.of());
        when(ideaService.listProjectIdeas(provider.getId(), otherProjectId))
                .thenThrow(new ForbiddenException("You do not have access to this business project"));

        String providerToken = jwtService.generateToken(provider);
        String adminToken = jwtService.generateToken(admin);

        // FR-01: Provider/dual-role account can read ideas on its own project.
        mockMvc.perform(get("/api/v1/projects/" + projectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(0));

        // Cross-owner project ideas remain strictly blocked (403).
        mockMvc.perform(get("/api/v1/projects/" + otherProjectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));

        mockMvc.perform(put("/api/v1/projects/" + projectId + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + UUID.randomUUID() + "\"}"))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));
    }

    @Test
    void rejectsSuspendedEntrepreneurTokenWith401() throws Exception {
        UUID projectId = UUID.randomUUID();
        User suspendedOwner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.SUSPENDED);
        when(userRepository.findById(suspendedOwner.getId())).thenReturn(Optional.of(suspendedOwner));

        String token = jwtService.generateToken(suspendedOwner);

        mockMvc.perform(get("/api/v1/projects/" + projectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401));
    }

    @Test
    void validatesIdeaCreationAndSelectionPayloadsWith400FieldErrors() throws Exception {
        UUID projectId = UUID.randomUUID();
        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        String token = jwtService.generateToken(owner);

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\": \"\", \"summary\": \"\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.title").exists())
                .andExpect(jsonPath("$.fieldErrors.summary").exists());

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/batch")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideas\": []}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.ideas").exists());

        mockMvc.perform(put("/api/v1/projects/" + projectId + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.ideaId").exists());
    }

    @Test
    void rejectsNullBatchEntryOversizedBatchAndMalformedProjectId() throws Exception {
        UUID projectId = UUID.randomUUID();
        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        String token = jwtService.generateToken(owner);

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/batch")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideas\": [null]}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors['ideas[0]']").exists());

        String twentyOneIdeas = IntStream.rangeClosed(1, 21)
                .mapToObj(i -> "{\"title\":\"Idea " + i + "\",\"summary\":\"S\"}")
                .collect(Collectors.joining(","));

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/batch")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideas\": [" + twentyOneIdeas + "]}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.ideas").exists());

        mockMvc.perform(get("/api/v1/projects/not-a-uuid/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400));
    }

    @Test
    void allowsEntrepreneurToSaveListSelectAndClearIdeas() throws Exception {
        UUID projectId = UUID.randomUUID();
        UUID ideaId = UUID.randomUUID();
        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        String token = jwtService.generateToken(owner);

        BusinessIdeaResponse savedIdea = new BusinessIdeaResponse(
                ideaId,
                projectId,
                "Neighborhood Coffee Stand",
                "Affordable iced coffee stand near university",
                objectMapper.readTree("{\"rentUsd\": 200}"),
                objectMapper.readTree("[{\"risk\": \"Rainy season footfall\", \"severity\": \"MEDIUM\"}]"),
                objectMapper.readTree("[\"Count daily foot traffic\"]"),
                false,
                Instant.now()
        );
        when(ideaService.createIdea(eq(owner.getId()), eq(projectId), any())).thenReturn(savedIdea);
        when(ideaService.listProjectIdeas(owner.getId(), projectId)).thenReturn(List.of(savedIdea));

        BusinessProjectResponse selectedProject = new BusinessProjectResponse(
                projectId,
                owner.getId(),
                ideaId,
                "Coffee Launch",
                new BigDecimal("2500.00"),
                "USD",
                "Phnom Penh",
                11.5564,
                104.9282,
                "Barista",
                "Steady profit",
                ProjectStatus.PLANNING,
                EntryMode.NEW,
                null,
                Instant.now()
        );
        when(ideaService.selectIdea(owner.getId(), projectId, ideaId)).thenReturn(selectedProject);

        BusinessProjectResponse clearedProject = new BusinessProjectResponse(
                projectId,
                owner.getId(),
                null,
                "Coffee Launch",
                new BigDecimal("2500.00"),
                "USD",
                "Phnom Penh",
                11.5564,
                104.9282,
                "Barista",
                "Steady profit",
                ProjectStatus.PLANNING,
                EntryMode.NEW,
                null,
                Instant.now()
        );
        when(ideaService.clearSelectedIdea(owner.getId(), projectId)).thenReturn(clearedProject);

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Neighborhood Coffee Stand",
                                  "summary": "Affordable iced coffee stand near university",
                                  "assumptions": {"rentUsd": 200},
                                  "risks": [{"risk": "Rainy season footfall", "severity": "MEDIUM"}],
                                  "validationChecklist": ["Count daily foot traffic"]
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.id").value(ideaId.toString()))
                .andExpect(jsonPath("$.data.risks[0].severity").value("MEDIUM"));

        mockMvc.perform(get("/api/v1/projects/" + projectId + "/ideas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(1));

        mockMvc.perform(put("/api/v1/projects/" + projectId + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"ideaId\": \"" + ideaId + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(ideaId.toString()))
                .andExpect(jsonPath("$.data.status").value("PLANNING"));

        mockMvc.perform(delete("/api/v1/projects/" + projectId + "/selected-idea")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.selectedIdeaId").value(nullValue()));
    }

    @Test
    void protectsGenerateEndpointAndAiHealthAndReturns201WhenIdeasGenerated() throws Exception {
        UUID projectId = UUID.randomUUID();
        UUID ideaId = UUID.randomUUID();
        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        User provider = buildUser(UserRole.PROVIDER, AccountStatus.ACTIVE);
        User admin = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        when(userRepository.findById(provider.getId())).thenReturn(Optional.of(provider));
        when(userRepository.findById(admin.getId())).thenReturn(Optional.of(admin));
        String ownerToken = jwtService.generateToken(owner);
        String providerToken = jwtService.generateToken(provider);
        String adminToken = jwtService.generateToken(admin);

        mockMvc.perform(get("/api/v1/ai/health"))
                .andExpect(status().isUnauthorized());

        when(fastApiAiClient.checkHealth()).thenReturn(new AiHealthResponse("UP", "ready", "Connected"));
        mockMvc.perform(get("/api/v1/ai/health")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("UP"));

        // ADMIN stays excluded from owner project idea generation.
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isForbidden());

        // PROVIDER attempting to generate ideas on another owner's project is blocked by ownership check (403).
        when(ideaGenerationService.generateAndSaveIdeas(eq(provider.getId()), eq(projectId), any()))
                .thenThrow(new ForbiddenException("You do not have access to this business project"));
        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden());

        BusinessIdeaResponse generatedIdea = new BusinessIdeaResponse(
                ideaId, projectId, "Mobile Coffee Cart", "Summary",
                null, null, null, false, Instant.now()
        );
        when(ideaGenerationService.generateAndSaveIdeas(eq(owner.getId()), eq(projectId), any()))
                .thenReturn(new GenerateBusinessIdeasResponse(
                        "RECOMMENDATIONS_AVAILABLE", "7.5.1", "smartrobor_v7_5", false,
                        "Disclaimer", null, null,
                        "DATA_UNAVAILABLE", "Data unavailable", "SIMULATED_ASSUMPTIONS_ONLY",
                        List.of("Data unavailable: collect 3 local supplier quotes"),
                        0, List.of(generatedIdea), null
                ));

        mockMvc.perform(post("/api/v1/projects/" + projectId + "/ideas/generate")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.recommendationStatus").value("RECOMMENDATIONS_AVAILABLE"))
                .andExpect(jsonPath("$.data.profitabilityPredictionEnabled").value(false))
                .andExpect(jsonPath("$.data.localMarketDataStatus").value("DATA_UNAVAILABLE"))
                .andExpect(jsonPath("$.data.localMarketDataMessage").value("Data unavailable"))
                .andExpect(jsonPath("$.data.assumptionLabel").value("SIMULATED_ASSUMPTIONS_ONLY"))
                .andExpect(jsonPath("$.data.localBenchmarksCount").value(0))
                .andExpect(jsonPath("$.data.ideas.length()").value(1));
    }

    private User buildUser(UserRole role, AccountStatus status) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail(role.name().toLowerCase() + "@smartrobor.test");
        user.setFullName(role.name() + " User");
        user.setRole(role);
        user.setAccountStatus(status);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        return user;
    }
}
