package com.smartrobor.backend.auth.controller;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doNothing;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.dto.PasswordResetOtpResponse;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpResponse;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.service.PasswordResetOtpService;
import com.smartrobor.backend.common.config.CorsProperties;
import com.smartrobor.backend.common.exception.GlobalExceptionHandler;
import com.smartrobor.backend.security.JwtAuthenticationFilter;
import com.smartrobor.backend.security.JwtProperties;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.security.RestAccessDeniedHandler;
import com.smartrobor.backend.security.RestAuthenticationEntryPoint;
import com.smartrobor.backend.security.SecurityConfig;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(controllers = PasswordResetOtpController.class)
@Import({
        SecurityConfig.class,
        JwtService.class,
        JwtAuthenticationFilter.class,
        RestAuthenticationEntryPoint.class,
        RestAccessDeniedHandler.class,
        GlobalExceptionHandler.class,
        PasswordResetOtpWebSecurityTest.TestPropsConfig.class
})
@TestPropertySource(properties = {
        "app.jwt.secret=test-smartrobor-jwt-secret-key-at-least-32-bytes",
        "app.jwt.issuer=smartrobor-backend",
        "app.jwt.expiration-ms=60000",
        "app.cors.allowed-origins=http://localhost:5173"
})
class PasswordResetOtpWebSecurityTest {

    @EnableConfigurationProperties({JwtProperties.class, CorsProperties.class})
    static class TestPropsConfig {
    }

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private UserRepository userRepository;

    @MockitoBean
    private PasswordResetOtpService passwordResetOtpService;

    @Test
    void allPasswordResetEndpointsArePublic() throws Exception {
        when(passwordResetOtpService.requestOtp(any()))
                .thenReturn(new PasswordResetOtpResponse("reset-id-1", "sokha@example.com", 180, 30));
        when(passwordResetOtpService.resendOtp(any()))
                .thenReturn(new PasswordResetOtpResponse("reset-id-1", "sokha@example.com", 180, 30));
        when(passwordResetOtpService.verifyOtp(any()))
                .thenReturn(new VerifyPasswordResetOtpResponse("reset-id-1", "sokha@example.com", "token-123", 300));
        doNothing().when(passwordResetOtpService).confirmReset(any());

        mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "sokha@example.com", "languagePreference": "km" }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.resetId").value("reset-id-1"));

        mockMvc.perform(post("/api/v1/auth/password-reset/resend-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "reset-id-1", "email": "sokha@example.com" }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.resetId").value("reset-id-1"));

        mockMvc.perform(post("/api/v1/auth/password-reset/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "reset-id-1", "email": "sokha@example.com", "otpCode": "123456" }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.resetToken").value("token-123"));

        mockMvc.perform(post("/api/v1/auth/password-reset/confirm")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "resetId": "reset-id-1",
                                  "email": "sokha@example.com",
                                  "resetToken": "token-123",
                                  "newPassword": "NewStrongPassword123"
                                }
                                """))
                .andExpect(status().isOk());
    }

    @Test
    void validatesPaddedEmailMissingFieldsAndPasswordPolicy() throws Exception {
        mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "  sokha@example.com  " }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.email").exists());

        mockMvc.perform(post("/api/v1/auth/password-reset/confirm")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "sokha@example.com",
                                  "newPassword": "short"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.resetId").exists())
                .andExpect(jsonPath("$.fieldErrors.resetToken").exists())
                .andExpect(jsonPath("$.fieldErrors.newPassword").exists());
    }
}
