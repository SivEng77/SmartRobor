package com.smartrobor.backend.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.reset;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.smartrobor.backend.auth.service.EmailOtpSender;
import com.smartrobor.backend.auth.service.RegistrationOtpService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

@SpringBootTest
@TestPropertySource(properties = {
        "app.auth.otp.delivery-mode=smtp",
        "app.auth.otp.require-for-direct-register=true",
        "app.auth.otp.expiry-seconds=180",
        "app.auth.otp.registration-lifetime-seconds=900",
        "app.auth.otp.resend-cooldown-seconds=0",
        "app.auth.otp.max-attempts=5",
        "app.auth.otp.cleanup-enabled=false"
})
class RegistrationOtpIntegrationTest extends AbstractPostgisIntegrationTest {

    @Autowired
    private WebApplicationContext webApplicationContext;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private RegistrationOtpService registrationOtpService;

    @MockitoBean
    private EmailOtpSender emailOtpSender;

    private MockMvc mockMvc;
    private AtomicReference<String> lastSentOtp;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.webAppContextSetup(webApplicationContext)
                .apply(springSecurity())
                .build();
        jdbcTemplate.execute("delete from public.registration_email_otps");
        jdbcTemplate.execute("delete from public.users");

        reset(emailOtpSender);
        lastSentOtp = new AtomicReference<>();
        doAnswer(invocation -> {
            lastSentOtp.set(invocation.getArgument(2, String.class));
            return null;
        }).when(emailOtpSender).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void fullTwoStepOtpFlowPersistsFailedAttemptsResendsAndActivatesVerifiedAccount() throws Exception {
        // Direct /register blocked when OTP required.
        mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "sokha.otp@smartrobor.test",
                                  "password": "StrongPassword123",
                                  "fullName": "Sokha Chan",
                                  "languagePreference": "km"
                                }
                                """))
                .andExpect(status().isBadRequest());

        // Step 1: pending row created, no user yet.
        MvcResult requestResult = mockMvc.perform(post("/api/v1/auth/register/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "Sokha.OTP@SmartRobor.TEST",
                                  "password": "StrongPassword123",
                                  "fullName": "Sokha Chan",
                                  "phone": "012345678",
                                  "languagePreference": "km"
                                }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.email").value("sokha.otp@smartrobor.test"))
                .andExpect(jsonPath("$.data.registrationId").isNotEmpty())
                .andReturn();

        String registrationId = objectMapper.readTree(requestResult.getResponse().getContentAsString())
                .path("data").path("registrationId").asText();
        String firstOtp = lastSentOtp.get();
        assertThat(firstOtp).matches("^\\d{6}$");
        assertThat(countRows("public.users", "sokha.otp@smartrobor.test")).isZero();
        assertThat(countRows("public.registration_email_otps", "sokha.otp@smartrobor.test")).isEqualTo(1);

        // Wrong attempts persist until lockout on attempt 6.
        String wrongCode = firstOtp.equals("000000") ? "111111" : "000000";
        for (int attempt = 1; attempt <= 5; attempt++) {
            mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content("""
                                    {
                                      "registrationId": "%s",
                                      "email": "sokha.otp@smartrobor.test",
                                      "otpCode": "%s"
                                    }
                                    """.formatted(registrationId, wrongCode)))
                    .andExpect(status().isBadRequest());
        }

        Integer persistedAttempts = jdbcTemplate.queryForObject(
                "select attempt_count from public.registration_email_otps where registration_id = ?",
                Integer.class,
                registrationId
        );
        assertThat(persistedAttempts).isEqualTo(5);

        mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "registrationId": "%s",
                                  "email": "sokha.otp@smartrobor.test",
                                  "otpCode": "%s"
                                }
                                """.formatted(registrationId, firstOtp)))
                .andExpect(status().isTooManyRequests());

        // Resend resets attempts and issues new code.
        mockMvc.perform(post("/api/v1/auth/register/resend-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "registrationId": "%s",
                                  "email": "sokha.otp@smartrobor.test"
                                }
                                """.formatted(registrationId)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.registrationId").value(registrationId));

        String freshOtp = lastSentOtp.get();
        assertThat(freshOtp).matches("^\\d{6}$");

        // Valid OTP creates ACTIVE user and returns JWT.
        MvcResult verifyResult = mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "registrationId": "%s",
                                  "email": "sokha.otp@smartrobor.test",
                                  "otpCode": "%s"
                                }
                                """.formatted(registrationId, freshOtp)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.user.accountStatus").value("ACTIVE"))
                .andExpect(jsonPath("$.data.accessToken").isNotEmpty())
                .andReturn();

        JsonNode verifyJson = objectMapper.readTree(verifyResult.getResponse().getContentAsString());
        String token = verifyJson.path("data").path("accessToken").asText();

        assertThat(countRows("public.users", "sokha.otp@smartrobor.test")).isEqualTo(1);
        assertThat(countRows("public.registration_email_otps", "sokha.otp@smartrobor.test")).isZero();

        // Consumed OTP replay returns 400.
        mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "registrationId": "%s",
                                  "email": "sokha.otp@smartrobor.test",
                                  "otpCode": "%s"
                                }
                                """.formatted(registrationId, freshOtp)))
                .andExpect(status().isBadRequest());

        // JWT works on /auth/me.
        mockMvc.perform(get("/api/v1/auth/me")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.email").value("sokha.otp@smartrobor.test"));

        // Login works with raw password (not double-hashed).
        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "sokha.otp@smartrobor.test",
                                  "password": "StrongPassword123"
                                }
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.accessToken").isNotEmpty());
    }

    @Test
    void rejectsEmailWithSurroundingWhitespace() throws Exception {
        mockMvc.perform(post("/api/v1/auth/register/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "  sokha.pad@smartrobor.test  ",
                                  "password": "StrongPassword123",
                                  "fullName": "Sokha Chan",
                                  "languagePreference": "km"
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.email").exists());
    }

    @Test
    void concurrentSignupsAreIsolatedAndExpiredPendingRowsArePurged() throws Exception {
        MvcResult first = mockMvc.perform(post("/api/v1/auth/register/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "dual@smartrobor.test",
                                  "password": "OwnerPassword123",
                                  "fullName": "Owner A",
                                  "languagePreference": "km"
                                }
                                """))
                .andExpect(status().isOk())
                .andReturn();
        String regA = objectMapper.readTree(first.getResponse().getContentAsString())
                .path("data").path("registrationId").asText();
        String otpA = lastSentOtp.get();

        MvcResult second = mockMvc.perform(post("/api/v1/auth/register/request-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "dual@smartrobor.test",
                                  "password": "OtherPassword999",
                                  "fullName": "Other B",
                                  "languagePreference": "en"
                                }
                                """))
                .andExpect(status().isOk())
                .andReturn();
        String regB = objectMapper.readTree(second.getResponse().getContentAsString())
                .path("data").path("registrationId").asText();
        String otpB = lastSentOtp.get();

        assertThat(regA).isNotEqualTo(regB);
        assertThat(countRows("public.registration_email_otps", "dual@smartrobor.test")).isEqualTo(2);

        if (!otpA.equals(otpB)) {
            mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content("""
                                    {
                                      "registrationId": "%s",
                                      "email": "dual@smartrobor.test",
                                      "otpCode": "%s"
                                    }
                                    """.formatted(regA, otpB)))
                    .andExpect(status().isBadRequest());
        }

        // Expire B and verify purge removes only B.
        jdbcTemplate.update(
                "update public.registration_email_otps "
                        + "set created_at = now() - interval '20 minutes', "
                        + "expires_at = now() - interval '5 minutes', "
                        + "registration_expires_at = now() - interval '5 minutes' "
                        + "where registration_id = ?",
                regB
        );
        int purged = registrationOtpService.purgeExpiredRegistrations();
        assertThat(purged).isEqualTo(1);
        assertThat(countRows("public.registration_email_otps", "dual@smartrobor.test")).isEqualTo(1);

        // Screen A verifies and activates Owner A.
        mockMvc.perform(post("/api/v1/auth/register/verify-otp")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "registrationId": "%s",
                                  "email": "dual@smartrobor.test",
                                  "otpCode": "%s"
                                }
                                """.formatted(regA, otpA)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.data.user.fullName").value("Owner A"));

        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "dual@smartrobor.test",
                                  "password": "OwnerPassword123"
                                }
                                """))
                .andExpect(status().isOk());
    }

    private int countRows(String table, String email) {
        Integer count = jdbcTemplate.queryForObject(
                "select count(*) from " + table + " where lower(email) = ?",
                Integer.class,
                email
        );
        return count != null ? count : 0;
    }
}
