package com.smartrobor.backend.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.ConfirmPasswordResetRequest;
import com.smartrobor.backend.auth.dto.LoginRequest;
import com.smartrobor.backend.auth.dto.PasswordResetOtpResponse;
import com.smartrobor.backend.auth.dto.RegisterOtpResponse;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.RequestPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.ResendRegistrationOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpResponse;
import com.smartrobor.backend.auth.dto.VerifyRegistrationOtpRequest;
import com.smartrobor.backend.auth.model.OtpChannel;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.service.AuthService;
import com.smartrobor.backend.auth.service.EmailOtpSender;
import com.smartrobor.backend.auth.service.PasswordResetOtpService;
import com.smartrobor.backend.auth.service.RegistrationOtpService;
import com.smartrobor.backend.auth.service.SmsOtpSender;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.TooManyRequestsException;
import com.smartrobor.backend.common.exception.UnauthorizedException;
import com.smartrobor.backend.security.JwtService;
import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.jdbc.core.JdbcTemplate;

/**
 * Verifies V5 schema constraints and full PlasGate SMS OTP lifecycle against isolated PostGIS:
 * SMS signup -> verified phone -> phone login -> duplicate phone conflict -> SMS password reset -> JWT revocation.
 */
@SpringBootTest(properties = {
        "app.auth.otp.delivery-mode=mock",
        "app.auth.otp.require-for-direct-register=true",
        "app.auth.otp.resend-cooldown-seconds=30",
        "app.auth.sms.delivery-mode=mock"
})
class PhoneOtpAuthIntegrationTest extends AbstractPostgisIntegrationTest {

    @TestConfiguration
    static class CapturingSmsConfig {
        static final AtomicReference<String> LAST_REG_OTP = new AtomicReference<>();
        static final AtomicReference<String> LAST_RESET_OTP = new AtomicReference<>();
        static final AtomicReference<String> LAST_TO = new AtomicReference<>();
        static final AtomicReference<String> LAST_EMAIL_REG_OTP = new AtomicReference<>();
        static final AtomicReference<String> LAST_EMAIL_TO = new AtomicReference<>();
        static volatile CountDownLatch RESET_LATCH = new CountDownLatch(1);

        @Bean
        @Primary
        SmsOtpSender capturingSmsOtpSender() {
            return new SmsOtpSender() {
                @Override
                public void sendRegistrationOtp(String phone, String fullName, String otpCode, String lang, int expiry) {
                    LAST_TO.set(phone);
                    LAST_REG_OTP.set(otpCode);
                }

                @Override
                public void sendPasswordResetOtp(String phone, String fullName, String otpCode, String lang, int expiry) {
                    LAST_TO.set(phone);
                    LAST_RESET_OTP.set(otpCode);
                    RESET_LATCH.countDown();
                }
            };
        }

        @Bean
        @Primary
        EmailOtpSender capturingEmailOtpSender() {
            return new EmailOtpSender() {
                @Override
                public void sendRegistrationOtp(String email, String fullName, String otpCode, String lang, int expiry) {
                    LAST_EMAIL_TO.set(email);
                    LAST_EMAIL_REG_OTP.set(otpCode);
                }

                @Override
                public void sendPasswordResetOtp(String email, String fullName, String otpCode, String lang, int expiry) {
                    LAST_EMAIL_TO.set(email);
                }
            };
        }
    }

    @Autowired
    private RegistrationOtpService registrationOtpService;

    @Autowired
    private PasswordResetOtpService passwordResetOtpService;

    @Autowired
    private AuthService authService;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private JwtService jwtService;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @BeforeEach
    void cleanDatabase() {
        CapturingSmsConfig.LAST_REG_OTP.set(null);
        CapturingSmsConfig.LAST_RESET_OTP.set(null);
        CapturingSmsConfig.LAST_TO.set(null);
        CapturingSmsConfig.LAST_EMAIL_REG_OTP.set(null);
        CapturingSmsConfig.LAST_EMAIL_TO.set(null);
        CapturingSmsConfig.RESET_LATCH = new CountDownLatch(1);
        jdbcTemplate.execute("delete from public.password_reset_otps");
        jdbcTemplate.execute("delete from public.registration_email_otps");
        jdbcTemplate.execute("delete from public.users");
    }

    @Test
    void smsRegistrationPhoneLoginResetAndDuplicateConflictWorkEndToEnd() throws Exception {
        // 1. Register phone-only (email = null, channel auto-detected as SMS) using formatted Cambodian number.
        RegisterOtpResponse reg = registrationOtpService.requestOtp(new RegisterRequest(
                null,
                "InitialPass123!",
                "Sokha SMS",
                "+855 12 345 678",
                UserRole.ENTREPRENEUR,
                "km",
                null
        ));
        assertThat(reg.channel()).isEqualTo(OtpChannel.SMS);
        assertThat(reg.email()).isNull();
        assertThat(reg.phone()).isEqualTo("85512345678");
        assertThat(CapturingSmsConfig.LAST_TO.get()).isEqualTo("85512345678");
        assertThat(CapturingSmsConfig.LAST_REG_OTP.get()).matches("\\d{6}");

        // 2. Verify SMS OTP creates phone-only user with phone_verified_at set and valid JWT.
        AuthResponse registered = registrationOtpService.verifyOtp(new VerifyRegistrationOtpRequest(
                reg.registrationId(),
                null,
                "85512345678",
                CapturingSmsConfig.LAST_REG_OTP.get()
        ));
        assertThat(registered.user().email()).isNull();
        assertThat(registered.user().phone()).isEqualTo("85512345678");
        assertThat(registered.user().phoneVerified()).isTrue();
        User saved = userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull("85512345678").orElseThrow();
        assertThat(saved.getEmail()).isNull();
        assertThat(saved.getPhoneVerifiedAt()).isNotNull();
        assertThat(jwtService.extractTokenClaims(registered.accessToken()))
                .contains(new JwtService.VerifiedToken(saved.getId(), saved.getTokenVersion()));

        // 3. Phone login works with local 012 format.
        AuthResponse phoneLogin = authService.login(new LoginRequest(null, "012 345 678", "InitialPass123!"));
        assertThat(phoneLogin.user().id()).isEqualTo(saved.getId());
        long tokenVersionBefore = jwtService.extractTokenClaims(phoneLogin.accessToken()).orElseThrow().tokenVersion();

        // 4. Duplicate phone-only SMS registration with same verified phone fails with 409 Conflict.
        assertThatThrownBy(() -> registrationOtpService.requestOtp(new RegisterRequest(
                null,
                "OtherPass123!",
                "Other User",
                "012345678",
                UserRole.ENTREPRENEUR,
                "en",
                OtpChannel.SMS
        ))).isInstanceOf(ConflictException.class);

        // 5. SMS password reset works end-to-end and bumps token_version.
        PasswordResetOtpResponse resetReq = passwordResetOtpService.requestOtp(
                new RequestPasswordResetOtpRequest(null, "012-345-678", "en")
        );
        assertThat(resetReq.channel()).isEqualTo(OtpChannel.SMS);
        assertThat(resetReq.phone()).isEqualTo("85512345678");
        assertThat(CapturingSmsConfig.RESET_LATCH.await(5, TimeUnit.SECONDS))
                .as("Timed out waiting for async SMS password reset dispatch")
                .isTrue();
        assertThat(CapturingSmsConfig.LAST_RESET_OTP.get()).matches("\\d{6}");

        VerifyPasswordResetOtpResponse verified = passwordResetOtpService.verifyOtp(
                new VerifyPasswordResetOtpRequest(resetReq.resetId(), null, "85512345678", CapturingSmsConfig.LAST_RESET_OTP.get())
        );
        assertThat(verified.channel()).isEqualTo(OtpChannel.SMS);

        passwordResetOtpService.confirmReset(new ConfirmPasswordResetRequest(
                resetReq.resetId(), null, "012 345 678", verified.resetToken(), "UpdatedPass456!"
        ));

        User updated = userRepository.findById(saved.getId()).orElseThrow();
        assertThat(updated.getTokenVersion()).isEqualTo(tokenVersionBefore + 1L);

        // Old password fails; new password succeeds via phone login.
        assertThatThrownBy(() -> authService.login(new LoginRequest(null, "012345678", "InitialPass123!")))
                .isInstanceOf(UnauthorizedException.class);
        AuthResponse relogin = authService.login(new LoginRequest(null, "012345678", "UpdatedPass456!"));
        assertThat(relogin.user().phoneVerified()).isTrue();
    }

    @Test
    void emailPendingWithOptionalPhoneDoesNotBlockOrGetDeletedBySmsRegistration() {
        // Scenario A: EMAIL pending with optional canonical phone first.
        RegisterOtpResponse emailReq = registrationOtpService.requestOtp(new RegisterRequest(
                "email.first@smartrobor.test",
                "EmailPass123!",
                "Email First",
                "85512345678",
                UserRole.ENTREPRENEUR,
                "en",
                OtpChannel.EMAIL
        ));
        String emailOtp = CapturingSmsConfig.LAST_EMAIL_REG_OTP.get();

        // SMS signup with the same phone must succeed immediately (EMAIL cooldown must not block SMS).
        RegisterOtpResponse smsReq = registrationOtpService.requestOtp(new RegisterRequest(
                null,
                "SmsPass123!",
                "SMS Second",
                "012 345 678",
                UserRole.ENTREPRENEUR,
                "km",
                OtpChannel.SMS
        ));
        String smsOtp = CapturingSmsConfig.LAST_REG_OTP.get();

        // Verifying SMS deletes only the SMS row; the pending EMAIL row survives in Postgres.
        AuthResponse smsAuth = registrationOtpService.verifyOtp(new VerifyRegistrationOtpRequest(
                smsReq.registrationId(), null, "85512345678", smsOtp
        ));
        assertThat(smsAuth.user().email()).isNull();
        assertThat(smsAuth.user().phoneVerified()).isTrue();
        assertThat(jdbcTemplate.queryForObject(
                "select count(*) from public.registration_email_otps where registration_id = ? and otp_channel = 'EMAIL'",
                Integer.class, emailReq.registrationId()
        )).isEqualTo(1);

        // Original EMAIL registration can still complete with phone left unverified.
        AuthResponse emailAuth = registrationOtpService.verifyOtp(new VerifyRegistrationOtpRequest(
                emailReq.registrationId(), "email.first@smartrobor.test", emailOtp
        ));
        assertThat(emailAuth.user().email()).isEqualTo("email.first@smartrobor.test");
        assertThat(emailAuth.user().phone()).isEqualTo("85512345678");
        assertThat(emailAuth.user().phoneVerified()).isFalse();
    }

    @Test
    void smsPendingFirstSurvivesEmailVerificationWithSameOptionalPhone() {
        // Scenario B: SMS pending first.
        RegisterOtpResponse smsReq = registrationOtpService.requestOtp(new RegisterRequest(
                null,
                "SmsFirst123!",
                "SMS First",
                "+855 12 345 678",
                UserRole.ENTREPRENEUR,
                "km",
                OtpChannel.SMS
        ));
        String smsOtp = CapturingSmsConfig.LAST_REG_OTP.get();

        // EMAIL signup using the same optional contact phone must succeed independently.
        RegisterOtpResponse emailReq = registrationOtpService.requestOtp(new RegisterRequest(
                "email.second@smartrobor.test",
                "EmailSecond123!",
                "Email Second",
                "85512345678",
                UserRole.ENTREPRENEUR,
                "en",
                OtpChannel.EMAIL
        ));
        String emailOtp = CapturingSmsConfig.LAST_EMAIL_REG_OTP.get();

        // Completing EMAIL deletes only the EMAIL row; the pending SMS row survives in Postgres.
        AuthResponse emailAuth = registrationOtpService.verifyOtp(new VerifyRegistrationOtpRequest(
                emailReq.registrationId(), "email.second@smartrobor.test", emailOtp
        ));
        assertThat(emailAuth.user().phoneVerified()).isFalse();
        assertThat(jdbcTemplate.queryForObject(
                "select count(*) from public.registration_email_otps where registration_id = ? and otp_channel = 'SMS'",
                Integer.class, smsReq.registrationId()
        )).isEqualTo(1);

        // Original SMS registration can still complete as a verified phone-only account.
        AuthResponse smsAuth = registrationOtpService.verifyOtp(new VerifyRegistrationOtpRequest(
                smsReq.registrationId(), null, "012 345 678", smsOtp
        ));
        assertThat(smsAuth.user().email()).isNull();
        assertThat(smsAuth.user().phone()).isEqualTo("85512345678");
        assertThat(smsAuth.user().phoneVerified()).isTrue();
    }

    @Test
    void sameChannelSmsCooldownAcrossFormatsAndConflictCleanupIsolateEmailPendingRow() {
        // Scenarios C & E: EMAIL holds optional phone 85512345678 while SMS holds same canonical phone.
        RegisterOtpResponse emailReq = registrationOtpService.requestOtp(new RegisterRequest(
                "email.keep@smartrobor.test",
                "EmailKeep123!",
                "Keep Email",
                "85512345678",
                UserRole.ENTREPRENEUR,
                "en",
                OtpChannel.EMAIL
        ));
        RegisterOtpResponse smsReq = registrationOtpService.requestOtp(new RegisterRequest(
                null,
                "SmsConflict123!",
                "SMS Conflict",
                "012 345 678",
                UserRole.ENTREPRENEUR,
                "km",
                OtpChannel.SMS
        ));

        // Different Cambodian phone formats cannot bypass same-channel SMS cooldown.
        assertThatThrownBy(() -> registrationOtpService.requestOtp(new RegisterRequest(
                null, "AnotherPass123!", "Retry", "+855-12-345-678", UserRole.ENTREPRENEUR, "en", OtpChannel.SMS
        ))).isInstanceOf(TooManyRequestsException.class);

        // Simulate an existing verified phone user, then trigger SMS duplicate conflict on resend.
        User existing = new User();
        existing.setFullName("Existing Verified");
        existing.setPhone("85512345678");
        existing.setPhoneVerifiedAt(java.time.Instant.now());
        existing.setPasswordHash("hashed");
        existing.setRole(UserRole.ENTREPRENEUR);
        existing.setAccountStatus(com.smartrobor.backend.auth.model.AccountStatus.ACTIVE);
        existing.setLanguagePreference("km");
        userRepository.saveAndFlush(existing);

        assertThatThrownBy(() -> registrationOtpService.resendOtp(
                new ResendRegistrationOtpRequest(smsReq.registrationId(), null, "85512345678")
        )).isInstanceOf(ConflictException.class);

        // SMS pending row is cleaned up while EMAIL pending row with the same optional phone survives.
        assertThat(jdbcTemplate.queryForObject(
                "select count(*) from public.registration_email_otps where registration_id = ? and otp_channel = 'SMS'",
                Integer.class, smsReq.registrationId()
        )).isZero();
        assertThat(jdbcTemplate.queryForObject(
                "select count(*) from public.registration_email_otps where registration_id = ? and otp_channel = 'EMAIL'",
                Integer.class, emailReq.registrationId()
        )).isEqualTo(1);
    }
}
