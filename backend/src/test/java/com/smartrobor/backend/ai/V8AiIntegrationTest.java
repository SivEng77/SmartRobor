package com.smartrobor.backend.ai;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.ai.client.FastApiAiClient;
import com.smartrobor.backend.ai.dto.BinaryExportPayload;
import com.smartrobor.backend.ai.repository.AiBusinessPlanRepository;
import com.smartrobor.backend.ai.repository.AiChatMessageRepository;
import com.smartrobor.backend.ai.repository.AiConversationRepository;
import com.smartrobor.backend.ai.repository.AiFinancialSimulationRepository;
import com.smartrobor.backend.ai.repository.AiRecommendationRunRepository;
import com.smartrobor.backend.ai.repository.AiRiskAssessmentRepository;
import com.smartrobor.backend.ai.repository.AiUserFeedbackRepository;
import com.smartrobor.backend.ai.repository.UserBusinessProfileRepository;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import com.smartrobor.backend.support.FastApiV75TestFixtures;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * Real PostgreSQL 16 + PostGIS 3.4 integration tests for V8.0 AI persistence,
 * V2 schema validation (ddl-auto=validate), idempotency, Khmer/English chat memory,
 * invalid budget/emergency-reserve guards, and strict cross-user ownership isolation.
 */
@SpringBootTest
@AutoConfigureMockMvc
class V8AiIntegrationTest extends AbstractPostgisIntegrationTest {

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Autowired private MockMvc mockMvc;
    @Autowired private JwtService jwtService;
    @Autowired private UserRepository userRepository;
    @Autowired private UserBusinessProfileRepository profileRepository;
    @Autowired private AiRecommendationRunRepository recommendationRunRepository;
    @Autowired private AiFinancialSimulationRepository financialSimulationRepository;
    @Autowired private AiRiskAssessmentRepository riskAssessmentRepository;
    @Autowired private AiConversationRepository conversationRepository;
    @Autowired private AiChatMessageRepository chatMessageRepository;
    @Autowired private AiBusinessPlanRepository businessPlanRepository;
    @Autowired private AiUserFeedbackRepository feedbackRepository;

    @MockitoBean
    private FastApiAiClient fastApiAiClient;

    @Test
    void profileUpsertAndEmergencyReserveExceedingBudgetRejectedWith400() throws Exception {
        User owner = createUser("profile-owner");
        String token = jwtService.generateToken(owner);

        // Invalid: emergency reserve > investment budget -> 400
        mockMvc.perform(put("/api/v1/ai/profile")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "province": "Phnom Penh",
                                  "preferredLanguage": "km",
                                  "investmentBudget": 1000,
                                  "emergencyReserve": 1500,
                                  "currency": "USD"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("emergencyReserve cannot exceed investmentBudget"));

        // Valid profile save & read back
        mockMvc.perform(put("/api/v1/ai/profile")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "province": "Phnom Penh",
                                  "latitude": 11.5564,
                                  "longitude": 104.9282,
                                  "preferredLanguage": "km",
                                  "investmentBudget": 3000,
                                  "emergencyReserve": 500,
                                  "currency": "USD",
                                  "premises": "rent",
                                  "riskTolerance": "moderate",
                                  "skills": ["barista", "sales"],
                                  "businessModes": ["physical", "online"]
                                }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.province").value("Phnom Penh"))
                .andExpect(jsonPath("$.data.investmentBudget").value(3000))
                .andExpect(jsonPath("$.data.emergencyReserve").value(500));

        assertThat(profileRepository.findByUserId(owner.getId())).isPresent();

        mockMvc.perform(get("/api/v1/ai/profile")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.preferredLanguage").value("km"));
    }

    @Test
    void recommendationAndFinancialSimulationPersistWithIdempotencyAndCrossUserIsolation() throws Exception {
        User owner = createUser("rec-owner");
        User attacker = createUser("rec-attacker");
        String ownerToken = jwtService.generateToken(owner);
        String attackerToken = jwtService.generateToken(attacker);

        JsonNode mockRec = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "PARTIAL_RECOMMENDATIONS",
                3,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        );
        when(fastApiAiClient.recommendV75(any())).thenReturn(mockRec);

        UUID reqKey = UUID.randomUUID();
        String recPayload = """
                {
                  "province": "Siem Reap",
                  "investmentBudget": 2500,
                  "emergencyReserve": 500,
                  "currency": "USD",
                  "preferredLanguage": "en",
                  "topN": 3
                }
                """;

        MvcResult first = mockMvc.perform(post("/api/v1/ai/recommendations")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .header("X-Request-Key", reqKey.toString())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(recPayload))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.profitabilityPredictionEnabled").value(false))
                .andExpect(jsonPath("$.data.recommendationStatus").value("PARTIAL_RECOMMENDATIONS"))
                .andReturn();

        String runId = objectMapper.readTree(first.getResponse().getContentAsString())
                .path("data").path("id").asString();

        // Retry with same X-Request-Key -> idempotent replay without calling FastAPI twice
        MvcResult replay = mockMvc.perform(post("/api/v1/ai/recommendations")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .header("X-Request-Key", reqKey.toString())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(recPayload))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.id").value(runId))
                .andReturn();
        assertThat(objectMapper.readTree(replay.getResponse().getContentAsString()).path("data").path("id").asString())
                .isEqualTo(runId);
        verify(fastApiAiClient, times(1)).recommendV75(any());

        // Cross-user isolation -> 403 Forbidden
        mockMvc.perform(get("/api/v1/ai/recommendations/" + runId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + attackerToken))
                .andExpect(status().isForbidden());

        // Financial simulation with simulatedEstimate=true and reserve > budget rejection
        mockMvc.perform(post("/api/v1/ai/financial/scenarios")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "businessId": "cafe",
                                  "investmentBudget": 1000,
                                  "emergencyReserve": 1200,
                                  "currency": "USD"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("emergencyReserve cannot exceed investmentBudget"));

        JsonNode finResponse = objectMapper.readTree("""
                {
                  "version": "7.5.1",
                  "engine": "smartrobor_v7_5_financial",
                  "disclaimer": "Simulated Cambodian financial estimates only.",
                  "capital_summary": { "total_startup_cost": 1800.00, "funding_gap": 0.00 },
                  "base_metrics": { "monthly_fixed_cost": 650.00, "break_even_revenue": 1300.00, "break_even_units_per_month": 520 }
                }
                """);
        when(fastApiAiClient.computeFinancialScenariosV75(any())).thenReturn(finResponse);

        MvcResult finRes = mockMvc.perform(post("/api/v1/ai/financial/scenarios")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "businessId": "cafe",
                                  "investmentBudget": 5000,
                                  "emergencyReserve": 1000,
                                  "premises": "rent",
                                  "currency": "USD"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.simulatedEstimate").value(true))
                .andExpect(jsonPath("$.data.startupCostBase").value(1800.00))
                .andExpect(jsonPath("$.data.breakEvenRevenue").value(1300.00))
                .andReturn();

        String simId = objectMapper.readTree(finRes.getResponse().getContentAsString())
                .path("data").path("id").asString();
        assertThat(financialSimulationRepository.findById(UUID.fromString(simId))).isPresent();

        mockMvc.perform(get("/api/v1/ai/financial/simulations/" + simId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + attackerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void bilingualConversationEnforcesPerConversationSr6IsolationAndBlocksCrossUserAccess() throws Exception {
        User owner = createUser("chat-owner");
        User attacker = createUser("chat-attacker");
        String ownerToken = jwtService.generateToken(owner);
        String attackerToken = jwtService.generateToken(attacker);

        // Create Khmer conversation
        MvcResult created = mockMvc.perform(post("/api/v1/ai/conversations")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\":\"ពិគ្រោះអាជីវកម្មកាហ្វេ\",\"language\":\"km\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.fastapiSessionToken").doesNotExist())
                .andReturn();

        UUID convId = UUID.fromString(
                objectMapper.readTree(created.getResponse().getContentAsString()).path("data").path("id").asString()
        );

        JsonNode khmerReply = objectMapper.readTree("""
                {
                  "version": "7.6.2",
                  "engine": "smartrobor_v7_6",
                  "language": "km",
                  "intent": "business_recommendation",
                  "generation_mode": "DETERMINISTIC_GROUNDED",
                  "profitability_prediction_enabled": false,
                  "answer": "ដោយមានដើមទុន ៣០០០ ដុល្លារ និងប្រាក់បម្រុង ៥០០ ដុល្លារ អាចពិចារណាហាងកាហ្វេចល័តនៅភ្នំពេញ។",
                  "memory_summary": { "layer_2_confirmed_profile": { "province": "Phnom Penh", "investment_budget": 3000 } }
                }
                """);
        when(fastApiAiClient.chatV76(any(), anyString(), anyBoolean())).thenReturn(khmerReply);

        UUID msgReqKey = UUID.randomUUID();
        mockMvc.perform(post("/api/v1/ai/conversations/" + convId + "/messages")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .header("X-Request-Key", msgReqKey.toString())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ ទុកបម្រុង ៥០០ ដុល្លារ នៅភ្នំពេញ\",\"language\":\"km\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.idempotentReplay").value(false))
                .andExpect(jsonPath("$.data.assistantMessage.language").value("km"))
                .andExpect(jsonPath("$.data.assistantMessage.profitabilityPredictionEnabled").value(false));

        // Verify server-side 64-hex sr6 token was forwarded to FastAPI
        ArgumentCaptor<String> tokenCaptor = ArgumentCaptor.forClass(String.class);
        verify(fastApiAiClient, times(1)).chatV76(any(), tokenCaptor.capture(), eq(false));
        assertThat(tokenCaptor.getValue()).matches("^[0-9a-f]{64}$");

        // Idempotent retry returns 200 without duplicating messages or re-calling FastAPI
        mockMvc.perform(post("/api/v1/ai/conversations/" + convId + "/messages")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .header("X-Request-Key", msgReqKey.toString())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ ទុកបម្រុង ៥០០ ដុល្លារ នៅភ្នំពេញ\",\"language\":\"km\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.idempotentReplay").value(true));
        verify(fastApiAiClient, times(1)).chatV76(any(), anyString(), anyBoolean());
        assertThat(chatMessageRepository.findAllByConversationIdOrderByCreatedAtAsc(convId)).hasSize(2);

        // Cross-user conversation isolation: attacker blocked on GET, POST message, and DELETE!
        mockMvc.perform(get("/api/v1/ai/conversations/" + convId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + attackerToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(post("/api/v1/ai/conversations/" + convId + "/messages")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + attackerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"hijack attempt\"}"))
                .andExpect(status().isForbidden());
        mockMvc.perform(delete("/api/v1/ai/conversations/" + convId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + attackerToken))
                .andExpect(status().isForbidden());

        // Owner can retrieve full history and delete cleanly
        mockMvc.perform(get("/api/v1/ai/conversations/" + convId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.messages.length()").value(2));
        mockMvc.perform(delete("/api/v1/ai/conversations/" + convId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk());
        assertThat(conversationRepository.findById(convId)).isEmpty();
    }

    @Test
    void businessPlanRiskAssessmentAndFeedbackPersistWithOwnershipIsolation() throws Exception {
        User owner = createUser("plan-owner");
        User attacker = createUser("plan-attacker");
        String ownerToken = jwtService.generateToken(owner);
        String attackerToken = jwtService.generateToken(attacker);

        when(fastApiAiClient.mintV7Session()).thenReturn(objectMapper.readTree("{\"token\":\"u_abc.sig123\"}"));
        when(fastApiAiClient.createV7Project(any(), eq("u_abc.sig123")))
                .thenReturn(objectMapper.readTree("{\"id\":\"v7_proj_1\"}"));
        when(fastApiAiClient.generateV7Plan(eq("v7_proj_1"), any(), eq("u_abc.sig123")))
                .thenReturn(objectMapper.readTree("""
                        {
                          "id": "v7_proj_1",
                          "version": 1,
                          "engine_version": "7.1.0",
                          "plan": { "section_count": 17, "language": "en" },
                          "swot": { "strengths": [{"text": "Low rent"}], "weaknesses": [], "opportunities": [], "threats": [] },
                          "canvas": { "block_order": ["key_partners"], "blocks": {"key_partners": []} }
                        }
                        """));
        when(fastApiAiClient.exportV7Document(eq("v7_proj_1"), eq("docx"), eq("en"), any(), eq("u_abc.sig123")))
                .thenReturn(new BinaryExportPayload(
                        "docx-content".getBytes(StandardCharsets.UTF_8),
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        "plan.docx"
                ));

        MvcResult planRes = mockMvc.perform(post("/api/v1/ai/plans")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "businessName": "Phnom Penh Coffee Cart",
                                  "businessCategory": "cafe",
                                  "province": "Phnom Penh",
                                  "investmentBudget": 3000,
                                  "emergencyReserve": 500,
                                  "language": "en"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.exportReady").value(true))
                .andExpect(jsonPath("$.data.fastapiV7Token").doesNotExist())
                .andExpect(jsonPath("$.data.profitabilityPredictionEnabled").value(false))
                .andReturn();

        UUID planId = UUID.fromString(
                objectMapper.readTree(planRes.getResponse().getContentAsString()).path("data").path("id").asString()
        );
        assertThat(businessPlanRepository.findById(planId)).isPresent();

        // Owner can access SWOT, Canvas, and DOCX export; attacker gets 403
        mockMvc.perform(get("/api/v1/ai/plans/" + planId + "/swot")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.strengths[0].text").value("Low rent"));
        mockMvc.perform(post("/api/v1/ai/plans/" + planId + "/export/docx")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk());
        mockMvc.perform(post("/api/v1/ai/plans/" + planId + "/export/docx")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + attackerToken))
                .andExpect(status().isForbidden());

        // Risk assessment + consumer feedback (APP_USER_FEEDBACK)
        when(fastApiAiClient.assessRiskV75(any())).thenReturn(objectMapper.readTree("""
                {
                  "version": "7.5.1",
                  "engine": "smartrobor_v7_5",
                  "profitability_prediction_enabled": false,
                  "business_risk_summary": { "overall_level": "MODERATE" },
                  "data_uncertainty_summary": { "overall_level": "HIGH" }
                }
                """));
        MvcResult riskRes = mockMvc.perform(post("/api/v1/ai/risk/assess")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"businessId\":\"cafe\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.businessRiskLevel").value("MODERATE"))
                .andExpect(jsonPath("$.data.dataUncertaintyLevel").value("HIGH"))
                .andReturn();
        assertThat(riskAssessmentRepository.findAllByUserIdOrderByCreatedAtDesc(owner.getId())).hasSize(1);

        UUID riskId = UUID.fromString(
                objectMapper.readTree(riskRes.getResponse().getContentAsString()).path("data").path("id").asString()
        );
        mockMvc.perform(post("/api/v1/ai/feedback")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "targetType": "RISK_ASSESSMENT",
                                  "targetId": "%s",
                                  "rating": 5,
                                  "helpful": true,
                                  "comment": "Clear separation between business risk and missing data."
                                }
                                """.formatted(riskId)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.feedbackScope").value("APP_USER_FEEDBACK"));
        assertThat(feedbackRepository.findAllByUserIdOrderByCreatedAtDesc(owner.getId())).hasSize(1);
    }

    private User createUser(String prefix) {
        User user = new User();
        user.setEmail(prefix + "-" + UUID.randomUUID() + "@example.com");
        user.setPasswordHash("bcrypt-placeholder");
        user.setFullName("SmartRobor Test " + prefix);
        user.setRole(UserRole.ENTREPRENEUR);
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference("km");
        return userRepository.saveAndFlush(user);
    }
}
