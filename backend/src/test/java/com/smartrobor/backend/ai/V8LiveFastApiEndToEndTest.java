package com.smartrobor.backend.ai;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * Live end-to-end integration test executing real HTTP requests from Spring Boot -> live FastAPI
 * (http://127.0.0.1:8172) and persisting verified results into real PostgreSQL 16 + PostGIS 3.4.
 *
 * Opt-in via: mvnw test -Dtest=V8LiveFastApiEndToEndTest -Dsmartrobor.live.ai=true
 */
@SpringBootTest
@AutoConfigureMockMvc
@EnabledIfSystemProperty(named = "smartrobor.live.ai", matches = "true")
@TestPropertySource(properties = {
        "app.ai.enabled=true",
        "app.ai.base-url=http://127.0.0.1:8172",
        "app.ai.connect-timeout-ms=5000",
        "app.ai.read-timeout-ms=20000",
        "app.ai.long-read-timeout-ms=45000"
})
class V8LiveFastApiEndToEndTest extends AbstractPostgisIntegrationTest {

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Autowired private MockMvc mockMvc;
    @Autowired private JwtService jwtService;
    @Autowired private UserRepository userRepository;

    @Test
    void liveEndToEndSpringBootToFastApiAndPostgisFlow() throws Exception {
        User user = new User();
        user.setEmail("live-e2e-" + UUID.randomUUID() + "@example.com");
        user.setPasswordHash("bcrypt-placeholder");
        user.setFullName("SmartRobor Live E2E");
        user.setRole(UserRole.ENTREPRENEUR);
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference("km");
        user = userRepository.saveAndFlush(user);
        String jwt = jwtService.generateToken(user);

        // 1. Live Health & Diagnostics
        mockMvc.perform(get("/api/v1/ai/health").header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("UP"));

        mockMvc.perform(get("/api/v1/ai/diagnostics").header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.profitability_prediction_enabled").value(false));

        // 2. Live V7.5 Recommendations persisted to PostgreSQL
        mockMvc.perform(post("/api/v1/ai/recommendations")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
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
                                  "skills": ["barista", "customer service"],
                                  "businessModes": ["physical", "online"],
                                  "topN": 3
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.profitabilityPredictionEnabled").value(false))
                .andExpect(jsonPath("$.data.returnedCount").value(3));

        // 3. Live V7.5 Financial Scenarios & What-If
        mockMvc.perform(post("/api/v1/ai/financial/scenarios")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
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
                .andExpect(jsonPath("$.data.simulatedEstimate").value(true));

        mockMvc.perform(post("/api/v1/ai/financial/what-if")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "whatIfType": "rent_increase_pct",
                                  "businessId": "cafe",
                                  "investmentBudget": 5000,
                                  "emergencyReserve": 1000,
                                  "premises": "rent",
                                  "currency": "USD",
                                  "parameter": 20,
                                  "language": "en"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.simulationType").value("WHAT_IF"));

        // 4. Live Risk Assessment, Market Analysis, Provinces, and MoC/OSM Directory
        mockMvc.perform(post("/api/v1/ai/risk/assess")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"businessId\":\"cafe\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.profitabilityPredictionEnabled").value(false));

        mockMvc.perform(post("/api/v1/ai/market/analyze")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"province\":\"Phnom Penh\",\"latitude\":11.5564,\"longitude\":104.9282,\"radiusM\":1000,\"businessId\":\"cafe\"}"))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/v1/ai/locations/provinces")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.provinces.length()").value(25));

        mockMvc.perform(get("/api/v1/ai/directory/moc/search?q=coffee&size=3")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.gps_fabricated").value(false));

        // 5. Live Multi-Turn Khmer/English Chat + NLU + RAG
        MvcResult convRes = mockMvc.perform(post("/api/v1/ai/conversations")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\":\"Live E2E Chat\",\"language\":\"km\"}"))
                .andExpect(status().isCreated())
                .andReturn();
        String convId = objectMapper.readTree(convRes.getResponse().getContentAsString())
                .path("data").path("id").asString();

        mockMvc.perform(post("/api/v1/ai/conversations/" + convId + "/messages")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ ទុកបម្រុង ៥០០ ដុល្លារ នៅភ្នំពេញ សូមណែនាំអាជីវកម្ម ៣\",\"language\":\"km\",\"useLlm\":false,\"topN\":3}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.assistantMessage.language").value("km"))
                .andExpect(jsonPath("$.data.assistantMessage.profitabilityPredictionEnabled").value(false));

        mockMvc.perform(post("/api/v1/ai/nlu/analyze")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"I have $2500 in Siem Reap\"}"))
                .andExpect(status().isOk());

        mockMvc.perform(post("/api/v1/ai/rag/search")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"query\":\"break even point coffee shop\",\"method\":\"rrf_filtered\",\"k\":3}"))
                .andExpect(status().isOk());

        // 6. Live V7 Business Plan Generation + SWOT + BMC + Real Binary DOCX/XLSX/JSON Exports
        MvcResult planRes = mockMvc.perform(post("/api/v1/ai/plans")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "businessName": "Live E2E Phnom Penh Cafe",
                                  "businessCategory": "cafe",
                                  "province": "Phnom Penh",
                                  "investmentBudget": 3000,
                                  "emergencyReserve": 500,
                                  "currency": "USD",
                                  "language": "en",
                                  "applySimulatedTemplate": true,
                                  "useLlm": false
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.exportReady").value(true))
                .andReturn();
        JsonNode planNode = objectMapper.readTree(planRes.getResponse().getContentAsString()).path("data");
        String planId = planNode.path("id").asString();

        mockMvc.perform(get("/api/v1/ai/plans/" + planId + "/swot")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/v1/ai/plans/" + planId + "/canvas")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk());

        MvcResult docx = mockMvc.perform(post("/api/v1/ai/plans/" + planId + "/export/docx")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk())
                .andReturn();
        assertThat(docx.getResponse().getContentAsByteArray().length).isGreaterThan(1000);

        MvcResult xlsx = mockMvc.perform(post("/api/v1/ai/plans/" + planId + "/export/xlsx")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk())
                .andReturn();
        assertThat(xlsx.getResponse().getContentAsByteArray().length).isGreaterThan(1000);

        MvcResult jsonExport = mockMvc.perform(post("/api/v1/ai/plans/" + planId + "/export/json")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt))
                .andExpect(status().isOk())
                .andReturn();
        assertThat(jsonExport.getResponse().getContentAsByteArray().length).isGreaterThan(500);
    }
}
