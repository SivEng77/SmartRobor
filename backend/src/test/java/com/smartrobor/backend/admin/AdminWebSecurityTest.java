package com.smartrobor.backend.admin;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.admin.controller.AdminController;
import com.smartrobor.backend.admin.dto.AdminPageResponse;
import com.smartrobor.backend.admin.service.AdminService;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.config.CorsProperties;
import com.smartrobor.backend.common.exception.GlobalExceptionHandler;
import com.smartrobor.backend.security.JwtAuthenticationFilter;
import com.smartrobor.backend.security.JwtProperties;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.security.RestAccessDeniedHandler;
import com.smartrobor.backend.security.RestAuthenticationEntryPoint;
import com.smartrobor.backend.security.SecurityConfig;
import java.time.Instant;
import java.util.List;
import java.util.Map;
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
 * Verifies ADMIN-only authorization, 401/403 enforcement, and DTO validation on /api/v1/admin/** endpoints.
 */
@WebMvcTest(controllers = {AdminController.class})
@Import({
        SecurityConfig.class,
        JwtService.class,
        JwtAuthenticationFilter.class,
        RestAuthenticationEntryPoint.class,
        RestAccessDeniedHandler.class,
        GlobalExceptionHandler.class,
        AdminWebSecurityTest.TestPropsConfig.class
})
@TestPropertySource(properties = {
        "app.jwt.secret=test-smartrobor-jwt-secret-key-at-least-32-bytes",
        "app.jwt.issuer=smartrobor-backend",
        "app.jwt.expiration-ms=60000",
        "app.cors.allowed-origins=http://localhost:5173"
})
class AdminWebSecurityTest {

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
    private AdminService adminService;

    @Test
    void rejectsUnauthenticatedAdminRequestsWith401() throws Exception {
        mockMvc.perform(get("/api/v1/admin/dashboard"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401));

        mockMvc.perform(get("/api/v1/admin/users"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401));
    }

    @Test
    void blocksEntrepreneurAndProviderWith403() throws Exception {
        User entrepreneur = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        User provider = buildUser(UserRole.PROVIDER, AccountStatus.ACTIVE);
        when(userRepository.findById(entrepreneur.getId())).thenReturn(Optional.of(entrepreneur));
        when(userRepository.findById(provider.getId())).thenReturn(Optional.of(provider));

        mockMvc.perform(get("/api/v1/admin/dashboard")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwtService.generateToken(entrepreneur)))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));

        mockMvc.perform(get("/api/v1/admin/provider-stores")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwtService.generateToken(provider)))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));

        // Stale ADMIN JWT whose live DB role was downgraded to PROVIDER must lose admin access immediately.
        User staleAdminClaim = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        User liveProvider = buildUser(UserRole.PROVIDER, AccountStatus.ACTIVE);
        liveProvider.setId(staleAdminClaim.getId());
        when(userRepository.findById(staleAdminClaim.getId())).thenReturn(Optional.of(liveProvider));
        mockMvc.perform(get("/api/v1/admin/dashboard")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwtService.generateToken(staleAdminClaim)))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));
    }

    @Test
    void blocksSuspendedAdminWith401() throws Exception {
        User suspendedAdmin = buildUser(UserRole.ADMIN, AccountStatus.SUSPENDED);
        when(userRepository.findById(suspendedAdmin.getId())).thenReturn(Optional.of(suspendedAdmin));

        mockMvc.perform(get("/api/v1/admin/dashboard")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwtService.generateToken(suspendedAdmin)))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void blocksStaleTokenVersionWith401() throws Exception {
        User staleTokenUser = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        staleTokenUser.setTokenVersion(0L);
        User liveUser = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        liveUser.setId(staleTokenUser.getId());
        liveUser.setTokenVersion(1L);
        when(userRepository.findById(staleTokenUser.getId())).thenReturn(Optional.of(liveUser));

        mockMvc.perform(get("/api/v1/admin/dashboard")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwtService.generateToken(staleTokenUser)))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void allowsActiveAdminToAccessDashboardUsersAndReviewEndpoints() throws Exception {
        User admin = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        when(userRepository.findById(admin.getId())).thenReturn(Optional.of(admin));
        String token = jwtService.generateToken(admin);

        when(adminService.getDashboard()).thenReturn(Map.of("kpis", Map.of("totalUsers", 12)));
        when(adminService.listUsers(any(), any(), any(), any(), any(), anyInt(), anyInt()))
                .thenReturn(new AdminPageResponse<>(List.of(), 0, 0, 6, Map.of("total", 0)));

        UUID storeId = UUID.randomUUID();
        when(adminService.reviewProviderStore(eq(admin.getId()), eq(storeId), any()))
                .thenReturn(Map.of("id", storeId.toString(), "moderationStatus", "APPROVED"));

        mockMvc.perform(get("/api/v1/admin/dashboard")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.kpis.totalUsers").value(12));

        mockMvc.perform(get("/api/v1/admin/users")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalElements").value(0));

        mockMvc.perform(patch("/api/v1/admin/provider-stores/" + storeId + "/review")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"decision\": \"APPROVED\", \"moderationNote\": \"Verified\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.moderationStatus").value("APPROVED"));
    }

    @Test
    void validatesBenchmarkCreationPayload() throws Exception {
        User admin = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        when(userRepository.findById(admin.getId())).thenReturn(Optional.of(admin));
        String token = jwtService.generateToken(admin);

        mockMvc.perform(post("/api/v1/admin/benchmarks")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"itemName\": \"\", \"minCostUsd\": -5}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.categoryId").exists())
                .andExpect(jsonPath("$.fieldErrors.itemName").exists())
                .andExpect(jsonPath("$.fieldErrors.minCostUsd").exists());
    }

    @Test
    void allowsAdminToManageCategoriesAndRejectsInvalidPayload() throws Exception {
        User admin = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        when(userRepository.findById(admin.getId())).thenReturn(Optional.of(admin));
        String token = jwtService.generateToken(admin);

        UUID categoryId = UUID.randomUUID();
        when(adminService.listCategories()).thenReturn(java.util.List.of(
                Map.of("id", categoryId.toString(), "nameEn", "Beverages", "nameKm", "ភេសជ្ជៈ", "listingType", "PRODUCT", "isActive", true)
        ));
        when(adminService.createCategory(any())).thenReturn(
                Map.of("id", categoryId.toString(), "nameEn", "Beverages", "nameKm", "ភេសជ្ជៈ", "listingType", "PRODUCT")
        );

        mockMvc.perform(get("/api/v1/admin/categories")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].nameEn").value("Beverages"));

        mockMvc.perform(post("/api/v1/admin/categories")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"nameEn\": \"Beverages\", \"nameKm\": \"ភេសជ្ជៈ\", \"listingType\": \"PRODUCT\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.id").value(categoryId.toString()));

        mockMvc.perform(post("/api/v1/admin/categories")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"nameEn\": \"\", \"nameKm\": \"\", \"listingType\": \"\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.nameEn").exists())
                .andExpect(jsonPath("$.fieldErrors.nameKm").exists())
                .andExpect(jsonPath("$.fieldErrors.listingType").exists());
    }

    private User buildUser(UserRole role, AccountStatus status) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail(role.name().toLowerCase() + "@smartrobor.test");
        user.setFullName("Test " + role.name());
        user.setRole(role);
        user.setAccountStatus(status);
        user.setLanguagePreference("en");
        user.setCreatedAt(Instant.now());
        return user;
    }
}
