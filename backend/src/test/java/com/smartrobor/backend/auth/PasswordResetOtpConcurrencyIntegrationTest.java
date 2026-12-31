package com.smartrobor.backend.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.reset;
import static org.mockito.Mockito.timeout;
import static org.mockito.Mockito.verify;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.admin.dto.AdminRequests.UpdateUserRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpdateUserStatusRequest;
import com.smartrobor.backend.admin.service.AdminService;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.service.EmailOtpSender;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.orm.ObjectOptimisticLockingFailureException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import tools.jackson.databind.ObjectMapper;

@SpringBootTest
@TestPropertySource(properties = {
        "app.auth.otp.delivery-mode=smtp",
        "app.auth.otp.expiry-seconds=180",
        "app.auth.otp.registration-lifetime-seconds=900",
        "app.auth.otp.reset-token-lifetime-seconds=300",
        "app.auth.otp.resend-cooldown-seconds=30",
        "app.auth.otp.max-attempts=5",
        "app.auth.otp.cleanup-enabled=false"
})
class PasswordResetOtpConcurrencyIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private WebApplicationContext webApplicationContext;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private AdminService adminService;

    @MockitoBean
    private EmailOtpSender emailOtpSender;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();
        jdbcTemplate.execute("delete from public.password_reset_otps");
        jdbcTemplate.execute("delete from public.users");
        reset(emailOtpSender);
    }

    @Test
    void simultaneousRequestOtpCallsSendOnlyOnceWithinCooldown() throws Exception {
        String email = "race.pwd@smartrobor.test";
        seedActiveUser(email);
        String body = """
                { "email": "%s", "languagePreference": "km" }
                """.formatted(email);

        List<Integer> statuses = runConcurrently(
                () -> postJson("/api/v1/auth/password-reset/request-otp", body),
                () -> postJson("/api/v1/auth/password-reset/request-otp", body)
        );

        assertThat(statuses).containsExactlyInAnyOrder(200, 429);
        verify(emailOtpSender, timeout(3000).times(1))
                .sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void unknownAndSuspendedEmailsEnforceSameCooldownAsActiveEmails() throws Exception {
        seedUser("suspended.cd@smartrobor.test", AccountStatus.SUSPENDED, UserRole.ENTREPRENEUR);
        seedUser("active.cd@smartrobor.test", AccountStatus.ACTIVE, UserRole.ENTREPRENEUR);

        for (String email : List.of("missing.cd@smartrobor.test", "suspended.cd@smartrobor.test", "active.cd@smartrobor.test")) {
            String reqBody = """
                    { "email": "%s" }
                    """.formatted(email);
            MvcResult first = mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(reqBody))
                    .andReturn();
            assertThat(first.getResponse().getStatus()).isEqualTo(200);
            String resetId = objectMapper.readTree(first.getResponse().getContentAsString())
                    .path("data").path("resetId").asText();

            assertThat(postJson("/api/v1/auth/password-reset/request-otp", reqBody)).isEqualTo(429);
            assertThat(postJson(
                    "/api/v1/auth/password-reset/resend-otp",
                    """
                            { "resetId": "%s", "email": "%s" }
                            """.formatted(resetId, email)
            )).isEqualTo(429);

            jdbcTemplate.update(
                    "update public.password_reset_otps set last_sent_at = now() - interval '31 seconds' where reset_id = ?",
                    resetId
            );
            assertThat(postJson(
                    "/api/v1/auth/password-reset/resend-otp",
                    """
                            { "resetId": "%s", "email": "%s" }
                            """.formatted(resetId, email)
            )).isEqualTo(200);
        }

        verify(emailOtpSender, timeout(3000).times(2))
                .sendPasswordResetOtp(org.mockito.ArgumentMatchers.eq("active.cd@smartrobor.test"), anyString(), anyString(), anyString(), anyInt());
        verify(emailOtpSender, never())
                .sendPasswordResetOtp(org.mockito.ArgumentMatchers.eq("missing.cd@smartrobor.test"), anyString(), anyString(), anyString(), anyInt());
        verify(emailOtpSender, never())
                .sendPasswordResetOtp(org.mockito.ArgumentMatchers.eq("suspended.cd@smartrobor.test"), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void concurrentSuspensionAndConfirmResetKeepsSuspensionEffective() throws Exception {
        User admin = seedUser("admin.lock@smartrobor.test", AccountStatus.ACTIVE, UserRole.ADMIN);
        User target = seedUser("target.lock@smartrobor.test", AccountStatus.ACTIVE, UserRole.ENTREPRENEUR);
        String preToken = loginAndGetToken(target.getEmail(), "StrongPass123");
        VerifiedReset verified = issueVerifiedReset(target.getEmail());

        List<Integer> outcomes = runConcurrently(
                () -> {
                    adminService.updateUserStatus(
                            admin.getId(),
                            target.getId(),
                            new UpdateUserStatusRequest(AccountStatus.SUSPENDED)
                    );
                    return 200;
                },
                () -> postJson(
                        "/api/v1/auth/password-reset/confirm",
                        """
                                {
                                  "resetId": "%s",
                                  "email": "%s",
                                  "resetToken": "%s",
                                  "newPassword": "NewResetPassword123!"
                                }
                                """.formatted(verified.resetId(), target.getEmail(), verified.resetToken())
                )
        );

        assertThat(outcomes.get(0)).isEqualTo(200);
        assertThat(outcomes.get(1)).isIn(200, 403);

        User reloaded = userRepository.findById(target.getId()).orElseThrow();
        assertThat(reloaded.getAccountStatus()).isEqualTo(AccountStatus.SUSPENDED);
        if (outcomes.get(1) == 200) {
            assertThat(passwordEncoder.matches("NewResetPassword123!", reloaded.getPasswordHash())).isTrue();
        }
        mockMvc.perform(get("/api/v1/auth/me").header(HttpHeaders.AUTHORIZATION, "Bearer " + preToken))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void staleUserSaveCannotRestoreOldPasswordAfterConfirmReset() throws Exception {
        User target = seedUser("stale.opt@smartrobor.test", AccountStatus.ACTIVE, UserRole.ENTREPRENEUR);
        User staleCopy = userRepository.findById(target.getId()).orElseThrow();
        VerifiedReset verified = issueVerifiedReset(target.getEmail());

        assertThat(postJson(
                "/api/v1/auth/password-reset/confirm",
                """
                        {
                          "resetId": "%s",
                          "email": "%s",
                          "resetToken": "%s",
                          "newPassword": "NewResetPassword123!"
                        }
                        """.formatted(verified.resetId(), target.getEmail(), verified.resetToken())
        )).isEqualTo(200);

        // Saving detached copy loaded before reset must fail with optimistic lock conflict.
        staleCopy.setFullName("Stale Overwrite");
        org.assertj.core.api.Assertions.assertThatThrownBy(() -> userRepository.saveAndFlush(staleCopy))
                .isInstanceOf(ObjectOptimisticLockingFailureException.class);

        User reloaded = userRepository.findById(target.getId()).orElseThrow();
        assertThat(passwordEncoder.matches("NewResetPassword123!", reloaded.getPasswordHash())).isTrue();
        assertThat(reloaded.getTokenVersion()).isEqualTo(1L);
    }

    @Test
    void concurrentAdminUpdateUserAndConfirmResetPreserveBothChanges() throws Exception {
        User admin = seedUser("admin.merge@smartrobor.test", AccountStatus.ACTIVE, UserRole.ADMIN);
        User target = seedUser("target.merge@smartrobor.test", AccountStatus.ACTIVE, UserRole.ENTREPRENEUR);
        VerifiedReset verified = issueVerifiedReset(target.getEmail());

        List<Integer> outcomes = runConcurrently(
                () -> {
                    adminService.updateUser(
                            admin.getId(),
                            target.getId(),
                            new UpdateUserRequest("Updated By Admin", "012999888", UserRole.ENTREPRENEUR, "en")
                    );
                    return 200;
                },
                () -> postJson(
                        "/api/v1/auth/password-reset/confirm",
                        """
                                {
                                  "resetId": "%s",
                                  "email": "%s",
                                  "resetToken": "%s",
                                  "newPassword": "MergedPassword123!"
                                }
                                """.formatted(verified.resetId(), target.getEmail(), verified.resetToken())
                )
        );

        assertThat(outcomes).containsExactly(200, 200);
        User reloaded = userRepository.findById(target.getId()).orElseThrow();
        assertThat(reloaded.getFullName()).isEqualTo("Updated By Admin");
        assertThat(passwordEncoder.matches("MergedPassword123!", reloaded.getPasswordHash())).isTrue();
        assertThat(reloaded.getTokenVersion()).isEqualTo(1L);
    }

    private record VerifiedReset(String resetId, String resetToken) {
    }

    private VerifiedReset issueVerifiedReset(String email) throws Exception {
        AtomicReference<String> otpRef = new AtomicReference<>();
        CountDownLatch latch = new CountDownLatch(1);
        reset(emailOtpSender);
        doAnswer(inv -> {
            otpRef.set(inv.getArgument(2, String.class));
            latch.countDown();
            return null;
        }).when(emailOtpSender).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        MvcResult req = mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "%s" }
                                """.formatted(email)))
                .andReturn();
        assertThat(req.getResponse().getStatus()).isEqualTo(200);
        String resetId = objectMapper.readTree(req.getResponse().getContentAsString())
                .path("data").path("resetId").asText();
        assertThat(latch.await(5, TimeUnit.SECONDS)).isTrue();

        MvcResult verify = mockMvc.perform(post("/api/v1/auth/password-reset/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "%s", "otpCode": "%s" }
                                """.formatted(resetId, email, otpRef.get())))
                .andReturn();
        assertThat(verify.getResponse().getStatus()).isEqualTo(200);
        String resetToken = objectMapper.readTree(verify.getResponse().getContentAsString())
                .path("data").path("resetToken").asText();
        return new VerifiedReset(resetId, resetToken);
    }

    private String loginAndGetToken(String email, String password) throws Exception {
        MvcResult login = mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "%s", "password": "%s" }
                                """.formatted(email, password)))
                .andReturn();
        assertThat(login.getResponse().getStatus()).isEqualTo(200);
        return objectMapper.readTree(login.getResponse().getContentAsString())
                .path("data").path("accessToken").asText();
    }

    @Test
    void resendJustBeforeAbsoluteExpiryKeepsCooldownForNewRequest() throws Exception {
        String email = "edge.pwd@smartrobor.test";
        seedActiveUser(email);

        MvcResult req = mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "%s" }
                                """.formatted(email)))
                .andReturn();
        assertThat(req.getResponse().getStatus()).isEqualTo(200);
        String resetId = objectMapper.readTree(req.getResponse().getContentAsString())
                .path("data").path("resetId").asText();

        jdbcTemplate.update(
                "update public.password_reset_otps "
                        + "set created_at = now() - interval '890 seconds', "
                        + "expires_at = now() + interval '10 seconds', "
                        + "request_expires_at = now() + interval '10 seconds', "
                        + "last_sent_at = now() - interval '60 seconds' "
                        + "where reset_id = ?",
                resetId
        );

        assertThat(postJson(
                "/api/v1/auth/password-reset/resend-otp",
                """
                        { "resetId": "%s", "email": "%s" }
                        """.formatted(resetId, email)
        )).isEqualTo(200);

        jdbcTemplate.update(
                "update public.password_reset_otps "
                        + "set expires_at = now() - interval '1 second', "
                        + "request_expires_at = now() - interval '1 second', "
                        + "last_sent_at = now() - interval '11 seconds' "
                        + "where reset_id = ?",
                resetId
        );

        String reqBody = """
                { "email": "%s" }
                """.formatted(email);
        assertThat(postJson("/api/v1/auth/password-reset/request-otp", reqBody)).isEqualTo(429);

        jdbcTemplate.update(
                "update public.password_reset_otps set last_sent_at = now() - interval '31 seconds' where reset_id = ?",
                resetId
        );
        assertThat(postJson("/api/v1/auth/password-reset/request-otp", reqBody)).isEqualTo(200);
        Integer rows = jdbcTemplate.queryForObject(
                "select count(*) from public.password_reset_otps where lower(email) = ?",
                Integer.class,
                email
        );
        assertThat(rows).isEqualTo(1);
    }

    private void seedActiveUser(String email) {
        seedUser(email, AccountStatus.ACTIVE, UserRole.ENTREPRENEUR);
    }

    private User seedUser(String email, AccountStatus status, UserRole role) {
        User user = new User();
        user.setEmail(email);
        user.setFullName("Race Reset");
        user.setPasswordHash(passwordEncoder.encode("StrongPass123"));
        user.setRole(role);
        user.setAccountStatus(status);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        return userRepository.saveAndFlush(user);
    }

    private int postJson(String path, String json) throws Exception {
        return mockMvc.perform(post(path)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(json))
                .andReturn()
                .getResponse()
                .getStatus();
    }

    private List<Integer> runConcurrently(Callable<Integer> task1, Callable<Integer> task2) throws Exception {
        ExecutorService executor = Executors.newFixedThreadPool(2);
        CountDownLatch ready = new CountDownLatch(2);
        CountDownLatch start = new CountDownLatch(1);
        try {
            Future<Integer> f1 = executor.submit(() -> {
                ready.countDown();
                start.await(5, TimeUnit.SECONDS);
                return task1.call();
            });
            Future<Integer> f2 = executor.submit(() -> {
                ready.countDown();
                start.await(5, TimeUnit.SECONDS);
                return task2.call();
            });
            assertThat(ready.await(5, TimeUnit.SECONDS)).isTrue();
            start.countDown();
            return List.of(f1.get(20, TimeUnit.SECONDS), f2.get(20, TimeUnit.SECONDS));
        } finally {
            executor.shutdownNow();
        }
    }
}
