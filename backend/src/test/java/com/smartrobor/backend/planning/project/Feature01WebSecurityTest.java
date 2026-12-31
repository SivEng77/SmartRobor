package com.smartrobor.backend.planning.project;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doNothing;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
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
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.GlobalExceptionHandler;
import com.smartrobor.backend.common.exception.UnauthorizedException;
import com.smartrobor.backend.planning.project.controller.BusinessProjectController;
import com.smartrobor.backend.planning.project.dto.BusinessProjectResponse;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.planning.project.service.BusinessProjectService;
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
 * Fast Web/Security slice tests verifying HTTP routing, DTO validation, JWT authentication,
 * live DB role/status enforcement, RBAC, and consistent JSON error payloads without a live database.
 */
@WebMvcTest(controllers = {AuthController.class, BusinessProjectController.class})
@Import({
        SecurityConfig.class,
        JwtService.class,
        JwtAuthenticationFilter.class,
        RestAuthenticationEntryPoint.class,
        RestAccessDeniedHandler.class,
        GlobalExceptionHandler.class,
        Feature01WebSecurityTest.TestPropsConfig.class
})
@TestPropertySource(properties = {
        "app.jwt.secret=test-smartrobor-jwt-secret-key-at-least-32-bytes",
        "app.jwt.issuer=smartrobor-backend",
        "app.jwt.expiration-ms=60000",
        "app.cors.allowed-origins=http://localhost:5173"
})
class Feature01WebSecurityTest {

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

    @Test
    void rejectsUnauthenticatedAccessToProjectsAndMeWithJson401() throws Exception {
        mockMvc.perform(get("/api/v1/projects"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401))
                .andExpect(jsonPath("$.path").value("/api/v1/projects"));

        mockMvc.perform(get("/api/v1/auth/me"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401))
                .andExpect(jsonPath("$.path").value("/api/v1/auth/me"));
    }

    @Test
    void allowsProviderOwnProjectsPerFr01AndBlocksAdminFromOwnerProjectsWith403() throws Exception {
        User provider = buildUser(UserRole.PROVIDER, AccountStatus.ACTIVE);
        User admin = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        UUID otherProjectId = UUID.randomUUID();
        when(userRepository.findById(provider.getId())).thenReturn(Optional.of(provider));
        when(userRepository.findById(admin.getId())).thenReturn(Optional.of(admin));
        when(authService.getCurrentUser(admin.getId())).thenReturn(UserProfileResponse.from(admin));
        when(projectService.listMyProjects(provider.getId())).thenReturn(List.of());
        when(projectService.getMyProject(provider.getId(), otherProjectId))
                .thenThrow(new ForbiddenException("You do not have access to this business project"));

        String providerToken = jwtService.generateToken(provider);
        String adminToken = jwtService.generateToken(admin);

        // FR-01: Provider/dual-role account retains access to its own private projects.
        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.length()").value(0));

        // Another owner's private project remains blocked with 403.
        mockMvc.perform(get("/api/v1/projects/" + otherProjectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + providerToken))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));

        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.role").value("ADMIN"));
    }

    @Test
    void ignoresStaleJwtRoleClaimAndUsesLiveDatabaseRole() throws Exception {
        // Issue token while user had ENTREPRENEUR role
        User tokenSnapshot = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        String staleRoleToken = jwtService.generateToken(tokenSnapshot);

        // Database now shows user's role is ADMIN (excluded from owner project endpoints)
        User liveDbUser = buildUser(UserRole.ADMIN, AccountStatus.ACTIVE);
        liveDbUser.setId(tokenSnapshot.getId());
        when(userRepository.findById(tokenSnapshot.getId())).thenReturn(Optional.of(liveDbUser));

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + staleRoleToken))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));
    }

    @Test
    void blocksSuspendedOrDeletedEntrepreneurImmediatelyEvenWithValidJwt() throws Exception {
        User suspendedOwner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.SUSPENDED);
        when(userRepository.findById(suspendedOwner.getId())).thenReturn(Optional.of(suspendedOwner));
        String suspendedToken = jwtService.generateToken(suspendedOwner);

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + suspendedToken))
                .andExpect(status().isUnauthorized());

        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + suspendedToken))
                .andExpect(status().isUnauthorized());

        User deletedOwner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(deletedOwner.getId())).thenReturn(Optional.empty());
        String deletedToken = jwtService.generateToken(deletedOwner);

        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + deletedToken))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void allowsActiveEntrepreneurCrudAndIgnoresClientSuppliedEntrepreneurId() throws Exception {
        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        String token = jwtService.generateToken(owner);

        UUID projectId = UUID.randomUUID();
        UUID forgedOwnerId = UUID.randomUUID();
        BusinessProjectResponse projectResponse = new BusinessProjectResponse(
                projectId,
                owner.getId(),
                null,
                "Smart Coffee Lab",
                new BigDecimal("2000.00"),
                "USD",
                "Phnom Penh",
                11.5564,
                104.9282,
                "Barista",
                "Open shop",
                ProjectStatus.DRAFT,
                EntryMode.NEW,
                null,
                Instant.now()
        );

        when(projectService.createProject(eq(owner.getId()), any())).thenReturn(projectResponse);
        when(projectService.listMyProjects(owner.getId())).thenReturn(List.of(projectResponse));
        when(projectService.updateMyProject(eq(owner.getId()), eq(projectId), any())).thenReturn(projectResponse);
        doNothing().when(projectService).deleteMyProject(owner.getId(), projectId);

        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "entrepreneurId": "%s",
                                  "title": "Smart Coffee Lab",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh",
                                  "budgetAmount": 2000.00,
                                  "skills": "Barista",
                                  "goals": "Open shop",
                                  "latitude": 11.5564,
                                  "longitude": 104.9282
                                }
                                """.formatted(forgedOwnerId)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.id").value(projectId.toString()))
                .andExpect(jsonPath("$.data.entrepreneurId").value(owner.getId().toString()))
                .andExpect(jsonPath("$.data.status").value("DRAFT"));

        verify(projectService).createProject(eq(owner.getId()), any());

        mockMvc.perform(get("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].title").value("Smart Coffee Lab"));

        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\": \"Updated Coffee Lab\"}"))
                .andExpect(status().isOk());

        mockMvc.perform(delete("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk());
    }

    @Test
    void returns400WithFieldErrorsForInvalidRegisterAndOversizedKhmerPassword() throws Exception {
        mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "not-an-email",
                                  "password": "short",
                                  "fullName": ""
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.email").exists())
                .andExpect(jsonPath("$.fieldErrors.password").exists())
                .andExpect(jsonPath("$.fieldErrors.fullName").exists());

        // 25 Khmer chars = 75 UTF-8 bytes -> must fail Bean Validation with 400 (never 500)
        String oversizedKhmer = "ក".repeat(25);
        mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "khmer@smartrobor.test",
                                  "password": "%s",
                                  "fullName": "Khmer Owner"
                                }
                                """.formatted(oversizedKhmer)))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.password").value("Password must not exceed 72 UTF-8 bytes"));
    }

    @Test
    void returns401ForOversizedLoginPasswordAnd400ForMalformedUuidOrInvalidEnum() throws Exception {
        String oversizedKhmer = "ក".repeat(25);
        when(authService.login(any())).thenThrow(new UnauthorizedException("Invalid email or password"));

        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "khmer@smartrobor.test",
                                  "password": "%s"
                                }
                                """.formatted(oversizedKhmer)))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.status").value(401));

        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        String token = jwtService.generateToken(owner);

        // Malformed UUID path variable -> 400
        mockMvc.perform(get("/api/v1/projects/not-a-valid-uuid")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400));

        // Invalid entryMode enum -> 400
        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Bad Enum Shop",
                                  "entryMode": "UNKNOWN_MODE",
                                  "province": "Phnom Penh"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400));

        // Invalid budget precision (>2 decimal places) -> 400 with fieldErrors.budgetAmount
        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Bad Budget Shop",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh",
                                  "budgetAmount": 120.123,
                                  "skills": "Sales",
                                  "goals": "Grow"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.budgetAmount").exists());
    }

    @Test
    void returns400WithConsistentFieldErrorsForProjectValidationRegressionsAndAllowsZeroCapital() throws Exception {
        User owner = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(owner.getId())).thenReturn(Optional.of(owner));
        String token = jwtService.generateToken(owner);
        UUID projectId = UUID.randomUUID();

        // 1. NEW missing budgetAmount, skills, and goals -> 400 with all three field errors
        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Incomplete Shop",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400))
                .andExpect(jsonPath("$.fieldErrors.budgetAmount").exists())
                .andExpect(jsonPath("$.fieldErrors.skills").exists())
                .andExpect(jsonPath("$.fieldErrors.goals").exists());

        // 2. NEW negative budget, blank skills/goals, unpaired latitude -> 400 with exact field errors
        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Invalid Shop",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh",
                                  "budgetAmount": -50.00,
                                  "skills": "   ",
                                  "goals": "",
                                  "latitude": 11.5564
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.budgetAmount").exists())
                .andExpect(jsonPath("$.fieldErrors.skills").exists())
                .andExpect(jsonPath("$.fieldErrors.goals").exists())
                .andExpect(jsonPath("$.fieldErrors.longitude").exists());

        // 3. EXISTING missing openedOn -> 400 with fieldErrors.openedOn
        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Existing Shop",
                                  "entryMode": "EXISTING",
                                  "province": "Siem Reap"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.openedOn").exists());

        // 4. NEW with zero capital -> 201 Created
        BusinessProjectResponse zeroBudgetResponse = new BusinessProjectResponse(
                projectId, owner.getId(), null, "Zero Capital Service", BigDecimal.ZERO, "USD",
                "Phnom Penh", null, null, "Design", "Get first clients", ProjectStatus.DRAFT, EntryMode.NEW, null, Instant.now()
        );
        when(projectService.createProject(eq(owner.getId()), any())).thenReturn(zeroBudgetResponse);
        mockMvc.perform(post("/api/v1/projects")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Zero Capital Service",
                                  "entryMode": "NEW",
                                  "province": "Phnom Penh",
                                  "budgetAmount": 0.00,
                                  "skills": "Design",
                                  "goals": "Get first clients"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.budgetAmount").value(0));

        // 5. PATCH blank skills/goals -> 400 with fieldErrors.skills and fieldErrors.goals
        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "skills": "   ",
                                  "goals": ""
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.skills").exists())
                .andExpect(jsonPath("$.fieldErrors.goals").exists());

        // 6. PATCH clearLocation=true + coordinates -> 400 with fieldErrors.clearLocation
        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "clearLocation": true,
                                  "latitude": 11.5564,
                                  "longitude": 104.9282
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.clearLocation").exists());

        // 7. Service-layer BadRequestException with fieldErrors (e.g., OPERATING without openedOn) -> 400 with fieldErrors
        when(projectService.updateMyProject(eq(owner.getId()), eq(projectId), any()))
                .thenThrow(new BadRequestException("Validation failed",
                        java.util.Map.of("openedOn", "openedOn date is required when project status is OPERATING")));
        mockMvc.perform(patch("/api/v1/projects/" + projectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"status\": \"OPERATING\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.openedOn").exists());
    }

    @Test
    void returns403WhenEntrepreneurRequestsUpdatesOrDeletesAnotherOwnersProject() throws Exception {
        User ownerB = buildUser(UserRole.ENTREPRENEUR, AccountStatus.ACTIVE);
        when(userRepository.findById(ownerB.getId())).thenReturn(Optional.of(ownerB));
        String tokenB = jwtService.generateToken(ownerB);

        UUID otherProjectId = UUID.randomUUID();
        when(projectService.getMyProject(ownerB.getId(), otherProjectId))
                .thenThrow(new ForbiddenException("You do not have access to this business project"));
        when(projectService.updateMyProject(eq(ownerB.getId()), eq(otherProjectId), any()))
                .thenThrow(new ForbiddenException("You do not have access to this business project"));
        org.mockito.Mockito.doThrow(new ForbiddenException("You do not have access to this business project"))
                .when(projectService).deleteMyProject(ownerB.getId(), otherProjectId);

        mockMvc.perform(get("/api/v1/projects/" + otherProjectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + tokenB))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));

        mockMvc.perform(patch("/api/v1/projects/" + otherProjectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + tokenB)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\": \"Hijacked\"}"))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));

        mockMvc.perform(delete("/api/v1/projects/" + otherProjectId)
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + tokenB))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.status").value(403));
    }

    private User buildUser(UserRole role, AccountStatus status) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail(role.name().toLowerCase() + "@smartrobor.test");
        user.setFullName("Test " + role.name());
        user.setRole(role);
        user.setAccountStatus(status);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        return user;
    }
}
