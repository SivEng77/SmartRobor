package com.smartrobor.backend.security;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.options;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.controller.AuthController;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.service.AuthService;
import com.smartrobor.backend.common.config.CorsProperties;
import com.smartrobor.backend.common.exception.GlobalExceptionHandler;
import com.smartrobor.backend.planning.project.controller.BusinessProjectController;
import com.smartrobor.backend.planning.project.service.BusinessProjectService;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.mock.web.MockHttpServletRequest;

/**
 * Regression tests for CORS configuration (localhost + 127.0.0.1 React/Flutter origins),
 * OPTIONS preflight handling, unauthorized origin rejection, wildcard safeguards, and JWT/RBAC preservation.
 */
@WebMvcTest(controllers = {AuthController.class, BusinessProjectController.class})
@ActiveProfiles("test")
@Import({
        SecurityConfig.class,
        JwtService.class,
        JwtAuthenticationFilter.class,
        RestAuthenticationEntryPoint.class,
        RestAccessDeniedHandler.class,
        GlobalExceptionHandler.class,
        CorsWebSecurityTest.TestPropsConfig.class
})
class CorsWebSecurityTest {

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
    private AuthService authService;

    @MockitoBean
    private BusinessProjectService projectService;

    @ParameterizedTest
    @ValueSource(strings = {
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000"
    })
    void allowsPreflightWithAuthorizationAndContentTypeForAllApprovedDevOrigins(String allowedOrigin) throws Exception {
        mockMvc.perform(options("/api/v1/projects")
                        .header(HttpHeaders.ORIGIN, allowedOrigin)
                        .header(HttpHeaders.ACCESS_CONTROL_REQUEST_METHOD, "POST")
                        .header(HttpHeaders.ACCESS_CONTROL_REQUEST_HEADERS, "Authorization, Content-Type"))
                .andExpect(status().isOk())
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, allowedOrigin))
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_CREDENTIALS, "true"))
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_HEADERS, org.hamcrest.Matchers.containsString("Authorization")))
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_HEADERS, org.hamcrest.Matchers.containsString("Content-Type")));
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "https://evil.example.com",
            "http://localhost:9999",
            "http://127.0.0.1:8080",
            "http://127.0.0.1:5173.evil.example"
    })
    void rejectsUnauthorizedOriginsOnPreflightAndActualRequests(String unauthorizedOrigin) throws Exception {
        mockMvc.perform(options("/api/v1/projects")
                        .header(HttpHeaders.ORIGIN, unauthorizedOrigin)
                        .header(HttpHeaders.ACCESS_CONTROL_REQUEST_METHOD, "GET")
                        .header(HttpHeaders.ACCESS_CONTROL_REQUEST_HEADERS, "Authorization"))
                .andExpect(status().isForbidden())
                .andExpect(header().doesNotExist(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN));

        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        String token = jwtService.generateToken(owner);

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.ORIGIN, unauthorizedOrigin)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isForbidden())
                .andExpect(header().doesNotExist(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN));
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000"
    })
    void enforcesJwtAuthenticationAndRbacAlongsideApprovedCorsOrigins(String allowedOrigin) throws Exception {
        // Without JWT -> 401 Unauthorized even from an approved browser origin.
        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.ORIGIN, allowedOrigin))
                .andExpect(status().isUnauthorized())
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, allowedOrigin))
                .andExpect(jsonPath("$.status").value(401));

        // With valid ENTREPRENEUR JWT -> 200 OK with matching CORS headers.
        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        when(projectService.listMyProjects(owner.getId())).thenReturn(List.of());
        when(authService.getCurrentUser(owner.getId())).thenReturn(UserProfileResponse.from(owner));
        String ownerToken = jwtService.generateToken(owner);

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.ORIGIN, allowedOrigin)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk())
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, allowedOrigin))
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_CREDENTIALS, "true"));

        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.ORIGIN, allowedOrigin)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + ownerToken))
                .andExpect(status().isOk())
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, allowedOrigin));

        // FR-01: PROVIDER JWT can access own /api/v1/projects -> 200 OK with CORS header.
        User provider = buildUser(UserRole.PROVIDER, AccountStatus.ACTIVE);
        when(userRepository.findById(provider.getId())).thenReturn(Optional.of(provider));
        when(projectService.listMyProjects(provider.getId())).thenReturn(List.of());
        String providerToken = jwtService.generateToken(provider);

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.ORIGIN, allowedOrigin)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isOk())
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, allowedOrigin));

        // With ADMIN JWT on owner-only /api/v1/projects -> 403 Forbidden (role separation intact).
        User admin = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        when(userRepository.findById(admin.getId())).thenReturn(Optional.of(admin));
        String adminToken = jwtService.generateToken(admin);

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.ORIGIN, allowedOrigin)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isForbidden())
                .andExpect(header().string(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, allowedOrigin));
    }

    @Test
    void rejectsWildcardOriginAndSupportsCustomExternalOriginConfiguration() {
        CorsProperties wildcardProps = new CorsProperties();
        wildcardProps.setAllowedOrigins(List.of("*"));
        SecurityConfig wildcardConfig = new SecurityConfig(null, null, null, wildcardProps);

        assertThatThrownBy(wildcardConfig::corsConfigurationSource)
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("Wildcard");

        CorsProperties customProps = new CorsProperties();
        customProps.setAllowedOrigins(List.of(" https://app.smartrobor.example/ ", "http://127.0.0.1:5174"));
        SecurityConfig customConfig = new SecurityConfig(null, null, null, customProps);
        CorsConfigurationSource source = customConfig.corsConfigurationSource();
        CorsConfiguration resolved = source.getCorsConfiguration(new MockHttpServletRequest("GET", "/api/v1/projects"));

        assertThat(resolved).isNotNull();
        assertThat(resolved.getAllowedOrigins())
                .containsExactly("https://app.smartrobor.example", "http://127.0.0.1:5174");
        assertThat(resolved.getAllowCredentials()).isTrue();
    }

    private User buildUser(UserRole role, AccountStatus status) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail(role.name().toLowerCase() + "@smartrobor.test");
        user.setFullName("CORS " + role.name());
        user.setRole(role);
        user.setAccountStatus(status);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        return user;
    }
}
