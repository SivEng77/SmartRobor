package com.smartrobor.backend.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.reset;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

import com.smartrobor.backend.auth.service.EmailOtpSender;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import tools.jackson.databind.ObjectMapper;

/** Verifies per-email advisory-lock cooldown serialization. */
@SpringBootTest
@TestPropertySource(properties = {
        "app.auth.otp.delivery-mode=smtp",
        "app.auth.otp.require-for-direct-register=true",
        "app.auth.otp.expiry-seconds=180",
        "app.auth.otp.registration-lifetime-seconds=900",
        "app.auth.otp.resend-cooldown-seconds=30",
        "app.auth.otp.max-attempts=5",
        "app.auth.otp.cleanup-enabled=false"
})
class RegistrationOtpConcurrencyIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private WebApplicationContext webApplicationContext;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @MockitoBean
    private EmailOtpSender emailOtpSender;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();
        jdbcTemplate.execute("delete from public.registration_email_otps");
        jdbcTemplate.execute("delete from public.users");
        reset(emailOtpSender);
    }

    @Test
    void simultaneousRequestOtpCallsSendOnlyOnceWithinCooldown() throws Exception {
        String email = "race.req@smartrobor.test";
        String bodyA = """
                {
                  "email": "%s",
                  "password": "PasswordA123",
                  "fullName": "Owner A",
                  "languagePreference": "km"
                }
                """.formatted(email);
        String bodyB = """
                {
                  "email": "%s",
                  "password": "PasswordB999",
                  "fullName": "Owner B",
                  "languagePreference": "en"
                }
                """.formatted(email);

        List<Integer> statuses = runConcurrently(
                () -> postJson("/api/v1/auth/register/request-otp", bodyA),
                () -> postJson("/api/v1/auth/register/request-otp", bodyB)
        );

        assertThat(statuses).containsExactlyInAnyOrder(200, 429);
        verify(emailOtpSender, times(1))
                .sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
        Integer rows = jdbcTemplate.queryForObject(
                "select count(*) from public.registration_email_otps where lower(email) = ?",
                Integer.class,
                email
        );
        assertThat(rows).isEqualTo(1);
    }

    @Test
    void simultaneousResendOtpCallsAcrossTwoRegistrationsSendOnlyOnceWithinCooldown() throws Exception {
        String email = "race.resend@smartrobor.test";
        String regA = requestOtpAndReturnId(email, "Owner A", "PasswordA123");
        ageAllPendingRows(email, 60);
        String regB = requestOtpAndReturnId(email, "Owner B", "PasswordB999");
        ageAllPendingRows(email, 60);
        reset(emailOtpSender);

        String resendA = """
                { "registrationId": "%s", "email": "%s" }
                """.formatted(regA, email);
        String resendB = """
                { "registrationId": "%s", "email": "%s" }
                """.formatted(regB, email);

        List<Integer> statuses = runConcurrently(
                () -> postJson("/api/v1/auth/register/resend-otp", resendA),
                () -> postJson("/api/v1/auth/register/resend-otp", resendB)
        );

        assertThat(statuses).containsExactlyInAnyOrder(200, 429);
        verify(emailOtpSender, times(1))
                .sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void simultaneousResendAndRequestOtpSendOnlyOnceWithinCooldown() throws Exception {
        String email = "race.mixed@smartrobor.test";
        String regA = requestOtpAndReturnId(email, "Owner A", "PasswordA123");
        ageAllPendingRows(email, 60);
        reset(emailOtpSender);

        String resendBody = """
                { "registrationId": "%s", "email": "%s" }
                """.formatted(regA, email);
        String requestBody = """
                {
                  "email": "%s",
                  "password": "PasswordB999",
                  "fullName": "Owner B",
                  "languagePreference": "en"
                }
                """.formatted(email);

        List<Integer> statuses = runConcurrently(
                () -> postJson("/api/v1/auth/register/resend-otp", resendBody),
                () -> postJson("/api/v1/auth/register/request-otp", requestBody)
        );

        assertThat(statuses).containsExactlyInAnyOrder(200, 429);
        verify(emailOtpSender, times(1))
                .sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void resendJustBeforeRegistrationExpiryEnforcesCooldownOnNewRequest() throws Exception {
        String email = "edge.expiry@smartrobor.test";
        String regId = requestOtpAndReturnId(email, "Edge User", "PasswordA123");

        // t=890s: 10s before registration expiry.
        jdbcTemplate.update(
                "update public.registration_email_otps "
                        + "set created_at = now() - interval '890 seconds', "
                        + "expires_at = now() + interval '10 seconds', "
                        + "registration_expires_at = now() + interval '10 seconds', "
                        + "last_sent_at = now() - interval '60 seconds' "
                        + "where registration_id = ?",
                regId
        );

        int resendStatus = postJson(
                "/api/v1/auth/register/resend-otp",
                """
                        { "registrationId": "%s", "email": "%s" }
                        """.formatted(regId, email)
        );
        assertThat(resendStatus).isEqualTo(200);

        // t=901s: expired, but 30s cooldown still active.
        jdbcTemplate.update(
                "update public.registration_email_otps "
                        + "set expires_at = now() - interval '1 second', "
                        + "registration_expires_at = now() - interval '1 second', "
                        + "last_sent_at = now() - interval '11 seconds' "
                        + "where registration_id = ?",
                regId
        );

        String newRequestBody = """
                {
                  "email": "%s",
                  "password": "PasswordNew123",
                  "fullName": "Edge User",
                  "languagePreference": "km"
                }
                """.formatted(email);
        assertThat(postJson("/api/v1/auth/register/request-otp", newRequestBody)).isEqualTo(429);

        // t=921s: cooldown ended -> purge old row and allow signup.
        jdbcTemplate.update(
                "update public.registration_email_otps "
                        + "set last_sent_at = now() - interval '31 seconds' "
                        + "where registration_id = ?",
                regId
        );
        assertThat(postJson("/api/v1/auth/register/request-otp", newRequestBody)).isEqualTo(200);
        Integer remainingRows = jdbcTemplate.queryForObject(
                "select count(*) from public.registration_email_otps where lower(email) = ?",
                Integer.class,
                email
        );
        assertThat(remainingRows).isEqualTo(1);
    }

    private String requestOtpAndReturnId(String email, String fullName, String password) throws Exception {
        MvcResult result = mockMvc.perform(post("/api/v1/auth/register/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "%s",
                                  "password": "%s",
                                  "fullName": "%s",
                                  "languagePreference": "km"
                                }
                                """.formatted(email, password, fullName)))
                .andReturn();
        assertThat(result.getResponse().getStatus()).isEqualTo(200);
        return objectMapper.readTree(result.getResponse().getContentAsString())
                .path("data").path("registrationId").asText();
    }

    private void ageAllPendingRows(String email, int secondsAgo) {
        jdbcTemplate.update(
                "update public.registration_email_otps "
                        + "set last_sent_at = now() - (? * interval '1 second') "
                        + "where lower(email) = ?",
                secondsAgo,
                email
        );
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
