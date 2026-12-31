package com.smartrobor.backend.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.reset;
import static org.mockito.Mockito.verify;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.service.EmailOtpSender;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.time.Instant;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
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
        "app.auth.otp.resend-cooldown-seconds=0",
        "app.auth.otp.max-attempts=5",
        "app.auth.otp.cleanup-enabled=false"
})
class PasswordResetOtpIntegrationTest extends AbstractPostgisIntegrationTest {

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

    @MockitoBean
    private EmailOtpSender emailOtpSender;

    private MockMvc mockMvc;
    private AtomicReference<String> lastSentOtp;
    private CountDownLatch mailLatch;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();
        jdbcTemplate.execute("delete from public.password_reset_otps");
        jdbcTemplate.execute("delete from public.users");

        reset(emailOtpSender);
        lastSentOtp = new AtomicReference<>();
        mailLatch = new CountDownLatch(1);
        doAnswer(invocation -> {
            lastSentOtp.set(invocation.getArgument(2, String.class));
            mailLatch.countDown();
            return null;
        }).when(emailOtpSender).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    private String awaitSentOtp() throws InterruptedException {
        assertThat(mailLatch.await(5, TimeUnit.SECONDS)).isTrue();
        return lastSentOtp.get();
    }

    @Test
    void fullResetFlowPersistsAttemptsResendsConfirmsSingleUseTokenAndRotatesPassword() throws Exception {
        seedUser("reset.user@smartrobor.test", "OldPassword123", AccountStatus.ACTIVE);

        // Login before reset to verify old JWT gets revoked.
        MvcResult preResetLogin = mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "reset.user@smartrobor.test", "password": "OldPassword123" }
                                """))
                .andExpect(status().isOk())
                .andReturn();
        String preResetToken = objectMapper.readTree(preResetLogin.getResponse().getContentAsString())
                .path("data").path("accessToken").asText();
        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + preResetToken))
                .andExpect(status().isOk());

        MvcResult reqResult = mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "Reset.User@SmartRobor.TEST", "languagePreference": "km" }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.resetId").isNotEmpty())
                .andReturn();

        String resetId = objectMapper.readTree(reqResult.getResponse().getContentAsString())
                .path("data").path("resetId").asText();
        String firstOtp = awaitSentOtp();
        assertThat(firstOtp).matches("^\\d{6}$");

        String wrongOtp = firstOtp.equals("000000") ? "111111" : "000000";
        for (int i = 0; i < 5; i++) {
            mockMvc.perform(post("/api/v1/auth/password-reset/verify-otp")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content("""
                                    { "resetId": "%s", "email": "reset.user@smartrobor.test", "otpCode": "%s" }
                                    """.formatted(resetId, wrongOtp)))
                    .andExpect(status().isBadRequest());
        }

        // Attempt 6 locked out with 429 even with correct OTP
        mockMvc.perform(post("/api/v1/auth/password-reset/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "reset.user@smartrobor.test", "otpCode": "%s" }
                                """.formatted(resetId, firstOtp)))
                .andExpect(status().isTooManyRequests());

        // Resend resets attempt count and sends fresh OTP
        mailLatch = new CountDownLatch(1);
        mockMvc.perform(post("/api/v1/auth/password-reset/resend-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "reset.user@smartrobor.test" }
                                """.formatted(resetId)))
                .andExpect(status().isOk());

        String freshOtp = awaitSentOtp();

        // Verify valid OTP -> single-use resetToken
        MvcResult verifyResult = mockMvc.perform(post("/api/v1/auth/password-reset/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "reset.user@smartrobor.test", "otpCode": "%s" }
                                """.formatted(resetId, freshOtp)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.resetToken").isNotEmpty())
                .andReturn();
        String resetToken = objectMapper.readTree(verifyResult.getResponse().getContentAsString())
                .path("data").path("resetToken").asText();

        // Replay of verified OTP must fail
        mockMvc.perform(post("/api/v1/auth/password-reset/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "reset.user@smartrobor.test", "otpCode": "%s" }
                                """.formatted(resetId, freshOtp)))
                .andExpect(status().isBadRequest());

        // Confirm password reset with Khmer/Unicode password
        String newPassword = "សួស្តីNewPass123!";
        mockMvc.perform(post("/api/v1/auth/password-reset/confirm")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "resetId": "%s",
                                  "email": "reset.user@smartrobor.test",
                                  "resetToken": "%s",
                                  "newPassword": "%s"
                                }
                                """.formatted(resetId, resetToken, newPassword)))
                .andExpect(status().isOk());

        // Replay of consumed resetToken must fail
        mockMvc.perform(post("/api/v1/auth/password-reset/confirm")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "resetId": "%s",
                                  "email": "reset.user@smartrobor.test",
                                  "resetToken": "%s",
                                  "newPassword": "AnotherPassword123!"
                                }
                                """.formatted(resetId, resetToken)))
                .andExpect(status().isBadRequest());

        // Pre-reset JWT must now be rejected with 401.
        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + preResetToken))
                .andExpect(status().isUnauthorized());

        // Old password fails (401), new password succeeds (200) and issues valid JWT.
        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "reset.user@smartrobor.test", "password": "OldPassword123" }
                                """))
                .andExpect(status().isUnauthorized());

        MvcResult postResetLogin = mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "reset.user@smartrobor.test", "password": "%s" }
                                """.formatted(newPassword)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.accessToken").isNotEmpty())
                .andReturn();
        String postResetToken = objectMapper.readTree(postResetLogin.getResponse().getContentAsString())
                .path("data").path("accessToken").asText();
        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + postResetToken))
                .andExpect(status().isOk());
    }

    @Test
    void unknownAndSuspendedUsersStoreNullUserIdRowsAndNeverSendEmailsOrIssueTokens() throws Exception {
        seedUser("suspended.reset@smartrobor.test", "OldPassword123", AccountStatus.SUSPENDED);

        MvcResult missingReq = mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "missing.reset@smartrobor.test" }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.resetId").isNotEmpty())
                .andReturn();
        String missingResetId = objectMapper.readTree(missingReq.getResponse().getContentAsString())
                .path("data").path("resetId").asText();

        MvcResult suspendedReq = mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "suspended.reset@smartrobor.test" }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.resetId").isNotEmpty())
                .andReturn();
        String suspendedResetId = objectMapper.readTree(suspendedReq.getResponse().getContentAsString())
                .path("data").path("resetId").asText();

        Integer nullUserRows = jdbcTemplate.queryForObject(
                "select count(*) from public.password_reset_otps where user_id is null",
                Integer.class
        );
        assertThat(nullUserRows).isEqualTo(2);

        // Resend keeps identical 200 shape for unknown and suspended accounts.
        mockMvc.perform(post("/api/v1/auth/password-reset/resend-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "missing.reset@smartrobor.test" }
                                """.formatted(missingResetId)))
                .andExpect(status().isOk());
        mockMvc.perform(post("/api/v1/auth/password-reset/resend-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "suspended.reset@smartrobor.test" }
                                """.formatted(suspendedResetId)))
                .andExpect(status().isOk());

        // Verify never issues a reset token for dummy rows.
        mockMvc.perform(post("/api/v1/auth/password-reset/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "missing.reset@smartrobor.test", "otpCode": "123456" }
                                """.formatted(missingResetId)))
                .andExpect(status().isBadRequest());

        verify(emailOtpSender, never()).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void slowAndFailingSmtpDoesNotBlockOrLeak503OnRequestAndResend() throws Exception {
        seedUser("timing.reset@smartrobor.test", "OldPassword123", AccountStatus.ACTIVE);
        CountDownLatch slowMailDone = new CountDownLatch(2);
        doAnswer(invocation -> {
            try {
                Thread.sleep(400);
                throw new ServiceUnavailableException("SMTP down");
            } finally {
                slowMailDone.countDown();
            }
        }).when(emailOtpSender).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        long reqStart = System.currentTimeMillis();
        MvcResult req = mockMvc.perform(post("/api/v1/auth/password-reset/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "email": "timing.reset@smartrobor.test" }
                                """))
                .andExpect(status().isOk())
                .andReturn();
        long reqElapsed = System.currentTimeMillis() - reqStart;
        assertThat(reqElapsed).isLessThan(350L);

        String resetId = objectMapper.readTree(req.getResponse().getContentAsString())
                .path("data").path("resetId").asText();

        long resendStart = System.currentTimeMillis();
        mockMvc.perform(post("/api/v1/auth/password-reset/resend-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                { "resetId": "%s", "email": "timing.reset@smartrobor.test" }
                                """.formatted(resetId)))
                .andExpect(status().isOk());
        long resendElapsed = System.currentTimeMillis() - resendStart;
        assertThat(resendElapsed).isLessThan(350L);

        assertThat(slowMailDone.await(5, TimeUnit.SECONDS)).isTrue();
    }

    private void seedUser(String email, String rawPassword, AccountStatus status) {
        User user = new User();
        user.setEmail(email);
        user.setFullName("Reset Tester");
        user.setPasswordHash(passwordEncoder.encode(rawPassword));
        user.setRole(UserRole.ENTREPRENEUR);
        user.setAccountStatus(status);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        userRepository.saveAndFlush(user);
    }
}
