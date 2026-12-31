package com.smartrobor.backend.auth.controller;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.RegisterOtpResponse;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.service.RegistrationOtpService;
import com.smartrobor.backend.common.config.CorsProperties;
import com.smartrobor.backend.common.exception.GlobalExceptionHandler;
import com.smartrobor.backend.security.JwtAuthenticationFilter;
import com.smartrobor.backend.security.JwtProperties;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.security.RestAccessDeniedHandler;
import com.smartrobor.backend.security.RestAuthenticationEntryPoint;
import com.smartrobor.backend.security.SecurityConfig;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(controllers = RegistrationOtpController.class)
@Import({
        SecurityConfig.class,
        JwtService.class,
        JwtAuthenticationFilter.class,
        RestAuthenticationEntryPoint.class,
        RestAccessDeniedHandler.class,
        GlobalExceptionHandler.class,
        RegistrationOtpWebSecurityTest.TestPropsConfig.class
})
@TestPropertySource(properties = {
        "app.jwt.secret=test-smartrobor-jwt-secret-key-at-least-32-bytes",
        "app.jwt.issuer=smartrobor-backend",
        "app.jwt.expiration-ms=60000",
        "app.cors.allowed-origins=http://localhost:5173"
})
class RegistrationOtpWebSecurityTest {

    @EnableConfigurationProperties({JwtProperties.class, CorsProperties.class})
    static class TestPropsConfig {
    }

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private UserRepository userRepository;

    @MockitoBean
    private RegistrationOtpService registrationOtpService;

    @Test
    void otpEndpointsArePubliclyAccessible() throws Exception {
        when(registrationOtpService.requestOtp(any()))
                .thenReturn(new RegisterOtpResponse("opaque-reg-id-1", "sokha@example.com", 180, 30));
        when(registrationOtpService.resendOtp(any()))
                .thenReturn(new RegisterOtpResponse("opaque-reg-id-1", "sokha@example.com", 180, 30));
        when(registrationOtpService.verifyOtp(any()))
                .thenReturn(AuthResponse.bearer(
                        "jwt-token",
                        60_000L,
                        new UserProfileResponse(
                                UUID.randomUUID(),
                                "sokha@example.com",
                                "Sokha Chan",
                                null,
                                UserRole.ENTREPRENEUR,
                                AccountStatus.ACTIVE,
                                "km",
                                Instant.now()
                        )
                ));

        mockMvc.perform(post("/api/v1/auth/register/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "sokha@example.com",
                                  "password": "StrongPassword123",
                                  "fullName": "Sokha Chan",
                                  "languagePreference": "km"
                                }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.registrationId").value("opaque-reg-id-1"))
                .andExpect(jsonPath("$.data.email").value("sokha@example.com"))
                .andExpect(jsonPath("$.data.expiresInSeconds").value(180));

        mockMvc.perform(post("/api/v1/auth/register/resend-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "registrationId": "opaque-reg-id-1",
                                  "email": "sokha@example.com"
                                }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.registrationId").value("opaque-reg-id-1"))
                .andExpect(jsonPath("$.data.resendCooldownSeconds").value(30));

        mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "registrationId": "opaque-reg-id-1",
                                  "email": "sokha@example.com",
                                  "otpCode": "123456"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.accessToken").value("jwt-token"))
                .andExpect(jsonPath("$.data.user.accountStatus").value("ACTIVE"));
    }

    @Test
    void verifyOtpRejectsMissingRegistrationIdInvalidEmailAndNonSixDigitCode() throws Exception {
        mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "not-an-email",
                                  "otpCode": "12ab"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400))
                .andExpect(jsonPath("$.fieldErrors.registrationId").exists())
                .andExpect(jsonPath("$.fieldErrors.email").exists())
                .andExpect(jsonPath("$.fieldErrors.otpCode").exists());
    }

    @Test
    void requestOtpRejectsEmailWithSurroundingWhitespace() throws Exception {
        mockMvc.perform(post("/api/v1/auth/register/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "  sokha@example.com  ",
                                  "password": "StrongPassword123",
                                  "fullName": "Sokha Chan",
                                  "languagePreference": "km"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400))
                .andExpect(jsonPath("$.fieldErrors.email").exists());
    }
}
