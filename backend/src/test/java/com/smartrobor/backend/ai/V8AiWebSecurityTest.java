package com.smartrobor.backend.ai;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.ai.controller.AiAssistantController;
import com.smartrobor.backend.ai.controller.AiBusinessPlanController;
import com.smartrobor.backend.ai.controller.AiDecisionSupportController;
import com.smartrobor.backend.ai.controller.AiMarketDirectoryController;
import com.smartrobor.backend.ai.dto.BinaryExportPayload;
import com.smartrobor.backend.ai.service.AiAssistantService;
import com.smartrobor.backend.ai.service.AiBusinessPlanService;
import com.smartrobor.backend.ai.service.AiDecisionSupportService;
import com.smartrobor.backend.ai.service.AiMarketDirectoryService;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.config.CorsProperties;
import com.smartrobor.backend.common.exception.GlobalExceptionHandler;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import com.smartrobor.backend.security.JwtAuthenticationFilter;
import com.smartrobor.backend.security.JwtProperties;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.security.RestAccessDeniedHandler;
import com.smartrobor.backend.security.RestAuthenticationEntryPoint;
import com.smartrobor.backend.security.SecurityConfig;
import java.nio.charset.StandardCharsets;
import java.util.Optional;
import java.util.UUID;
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

/**
 * Web/Security slice tests for V8.0 AI controllers: JWT authentication, suspended account blocking,
 * DTO validation (negative budgets, blank chat messages), binary export headers, and 503 handling.
 */
@WebMvcTest(controllers = {
        AiDecisionSupportController.class,
        AiMarketDirectoryController.class,
        AiAssistantController.class,
        AiBusinessPlanController.class
})
@Import({
        SecurityConfig.class,
        JwtService.class,
        JwtAuthenticationFilter.class,
        RestAuthenticationEntryPoint.class,
        RestAccessDeniedHandler.class,
        GlobalExceptionHandler.class,
        V8AiWebSecurityTest.TestPropsConfig.class
})
@TestPropertySource(properties = {
        "app.jwt.secret=test-smartrobor-jwt-secret-key-at-least-32-bytes",
        "app.jwt.issuer=smartrobor-backend",
        "app.jwt.expiration-ms=60000",
        "app.cors.allowed-origins=http://localhost:5173"
})
class V8AiWebSecurityTest {

    @EnableConfigurationProperties({JwtProperties.class, CorsProperties.class})
    static class TestPropsConfig {
    }

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private JwtService jwtService;

    @MockitoBean
    private UserRepository userRepository;

    @MockitoBean
    private AiDecisionSupportService decisionSupportService;

    @MockitoBean
    private AiMarketDirectoryService marketDirectoryService;

    @MockitoBean
    private AiAssistantService assistantService;

    @MockitoBean
    private AiBusinessPlanService businessPlanService;

    @Test
    void rejectsUnauthenticatedCallsAcrossAllV8AiEndpointsWith401() throws Exception {
        mockMvc.perform(get("/api/v1/ai/conversations"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/v1/ai/recommendations")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/v1/ai/financial/scenarios")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/v1/ai/plans"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/v1/ai/directory/businesses"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void rejectsSuspendedUserWith401Or403() throws Exception {
        User suspended = activeUser(UserRole.ENTREPRENEUR);
        suspended.setAccountStatus(AccountStatus.SUSPENDED);
        String token = jwtService.generateToken(suspended);
        when(userRepository.findById(suspended.getId())).thenReturn(Optional.of(suspended));

        mockMvc.perform(get("/api/v1/ai/conversations")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void rejectsNegativeBudgetAndBlankMessagesWith400ValidationError() throws Exception {
        User user = activeUser(UserRole.ENTREPRENEUR);
        String token = jwtService.generateToken(user);
        when(userRepository.findById(user.getId())).thenReturn(Optional.of(user));

        mockMvc.perform(post("/api/v1/ai/financial/scenarios")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"businessId\":\"cafe\",\"investmentBudget\":-500,\"emergencyReserve\":100}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.investmentBudget").exists());

        mockMvc.perform(post("/api/v1/ai/conversations/" + UUID.randomUUID() + "/messages")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"   \"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.message").exists());

        mockMvc.perform(put("/api/v1/ai/profile")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"availableHoursPerWeek\":200}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.availableHoursPerWeek").exists());
    }

    @Test
    void streamsBinaryExportWithAttachmentHeaderAndHandles503Cleanly() throws Exception {
        User user = activeUser(UserRole.ENTREPRENEUR);
        String token = jwtService.generateToken(user);
        when(userRepository.findById(user.getId())).thenReturn(Optional.of(user));
        UUID planId = UUID.randomUUID();

        byte[] content = "xlsx-bytes".getBytes(StandardCharsets.UTF_8);
        when(businessPlanService.exportPlanDocument(eq(user.getId()), eq(planId), eq("xlsx"), any(), any()))
                .thenReturn(new BinaryExportPayload(
                        content,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        "smartrobor-financials.xlsx"
                ));

        mockMvc.perform(post("/api/v1/ai/plans/" + planId + "/export/xlsx")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(header().string(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"smartrobor-financials.xlsx\""))
                .andExpect(header().string(HttpHeaders.CACHE_CONTROL, "no-store"));

        when(marketDirectoryService.getDirectoryStatistics())
                .thenThrow(new ServiceUnavailableException("AI service is unreachable"));

        mockMvc.perform(get("/api/v1/ai/directory/statistics")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.status").value(503));
    }

    private User activeUser(UserRole role) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail("v8-sec-" + UUID.randomUUID() + "@example.com");
        user.setPasswordHash("hashed");
        user.setFullName("V8 Security Tester");
        user.setRole(role);
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference("km");
        return user;
    }
}
