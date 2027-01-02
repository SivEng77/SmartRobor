package com.smartrobor.backend.auth.validation;

import static org.assertj.core.api.Assertions.assertThat;

import com.smartrobor.backend.auth.dto.ConfirmPasswordResetRequest;
import com.smartrobor.backend.auth.dto.LoginRequest;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.RequestPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.ResendPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.ResendRegistrationOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyRegistrationOtpRequest;
import com.smartrobor.backend.auth.model.OtpChannel;
import com.smartrobor.backend.auth.model.UserRole;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import jakarta.validation.ValidatorFactory;
import java.util.List;
import java.util.Set;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

/**
 * Verifies real Hibernate Validator behavior across all authentication DTOs
 * so Flutter's centralized EmailValidator stays aligned with the backend source of truth.
 */
class AuthEmailValidationCompatibilityTest {

    private static ValidatorFactory validatorFactory;
    private static Validator validator;

    private static final String LOCAL_64 = "a".repeat(64) + "@example.com";
    private static final String LOCAL_65 = "a".repeat(65) + "@example.com";
    private static final String LABEL_63 = "user@" + "a".repeat(63) + ".com";
    private static final String LABEL_64 = "user@" + "a".repeat(64) + ".com";
    // Valid multi-label domains keeping every DNS label <= 60 chars to isolate @Size(max = 255).
    private static final String TOTAL_255 =
            "a".repeat(64) + "@" + "b".repeat(60) + "." + "c".repeat(60) + "." + "d".repeat(60) + ".efg.com";
    private static final String TOTAL_256 =
            "a".repeat(64) + "@" + "b".repeat(60) + "." + "c".repeat(60) + "." + "d".repeat(60) + ".efgh.com";

    private static final List<String> SHARED_VALID_EMAILS = List.of(
            "o'connor@example.com",
            "sample+1@example.com",
            "first.last@example.com",
            "user_name@example.com",
            "user@example.co.uk",
            "owner@smartrobor.test",
            "user!#$%&'*+-/=?^_`{|}~@example.com",
            LOCAL_64,
            LABEL_63,
            TOTAL_255
    );

    private static final List<String> SHARED_INVALID_EMAILS = List.of(
            "",
            "   ",
            LOCAL_65,
            TOTAL_256,
            LABEL_64,
            "plainaddress",
            "@example.com",
            "user@",
            "a@b@example.com",
            ".user@example.com",
            "user.@example.com",
            "user..name@example.com",
            "user@.example.com",
            "user@example.com.",
            "user@example..com",
            "user@-example.com",
            "user@example-.com",
            "user name@example.com",
            " user@example.com ",
            "012345678",
            "+855 12 345 678"
    );

    // Accepted by Hibernate @Email but intentionally rejected by Flutter's stricter client guard.
    private static final List<String> BACKEND_ONLY_ACCEPTED = List.of(
            "user@localhost",
            "\"quoted local\"@example.com",
            "user@[127.0.0.1]",
            "user@example.c"
    );

    @BeforeAll
    static void initValidator() {
        validatorFactory = Validation.buildDefaultValidatorFactory();
        validator = validatorFactory.getValidator();
    }

    @AfterAll
    static void closeValidator() {
        validatorFactory.close();
    }

    @Test
    void acceptsAllSharedValidEmailsAcrossAllAuthDtos() {
        assertThat(TOTAL_255).hasSize(255);
        assertThat(LOCAL_64.indexOf('@')).isEqualTo(64);
        assertThat(LABEL_63.substring(LABEL_63.indexOf('@') + 1, LABEL_63.indexOf('.'))).hasSize(63);

        for (String email : SHARED_VALID_EMAILS) {
            assertNoEmailViolation("LoginRequest", email, new LoginRequest(email, "StrongPass123!"));
            assertNoEmailViolation("RegisterRequest", email, new RegisterRequest(
                    email, "StrongPass123!", "Sokha Chan", null, UserRole.ENTREPRENEUR, "km"));
            assertNoEmailViolation("RequestPasswordResetOtpRequest", email,
                    new RequestPasswordResetOtpRequest(email, "en"));
            assertNoEmailViolation("ConfirmPasswordResetRequest", email,
                    new ConfirmPasswordResetRequest("reset-1", email, "token-1", "StrongPass123!"));
            assertNoEmailViolation("ResendPasswordResetOtpRequest", email,
                    new ResendPasswordResetOtpRequest("reset-1", email));
            assertNoEmailViolation("VerifyPasswordResetOtpRequest", email,
                    new VerifyPasswordResetOtpRequest("reset-1", email, "123456"));
            assertNoEmailViolation("ResendRegistrationOtpRequest", email,
                    new ResendRegistrationOtpRequest("reg-1", email));
            assertNoEmailViolation("VerifyRegistrationOtpRequest", email,
                    new VerifyRegistrationOtpRequest("reg-1", email, "123456"));
        }
    }

    @Test
    void rejectsAllSharedInvalidEmailsAcrossAllAuthDtos() {
        assertThat(TOTAL_256).hasSize(256);
        assertThat(LOCAL_65.indexOf('@')).isEqualTo(65);
        assertThat(LABEL_64.substring(LABEL_64.indexOf('@') + 1, LABEL_64.indexOf('.'))).hasSize(64);

        for (String email : SHARED_INVALID_EMAILS) {
            assertHasEmailViolation("LoginRequest", email, new LoginRequest(email, "StrongPass123!"));
            assertHasEmailViolation("RegisterRequest", email, new RegisterRequest(
                    email, "StrongPass123!", "Sokha Chan", null, UserRole.ENTREPRENEUR, "km"));
            assertHasEmailViolation("RequestPasswordResetOtpRequest", email,
                    new RequestPasswordResetOtpRequest(email, "en"));
            assertHasEmailViolation("ConfirmPasswordResetRequest", email,
                    new ConfirmPasswordResetRequest("reset-1", email, "token-1", "StrongPass123!"));
            assertHasEmailViolation("ResendPasswordResetOtpRequest", email,
                    new ResendPasswordResetOtpRequest("reset-1", email));
            assertHasEmailViolation("VerifyPasswordResetOtpRequest", email,
                    new VerifyPasswordResetOtpRequest("reset-1", email, "123456"));
            assertHasEmailViolation("ResendRegistrationOtpRequest", email,
                    new ResendRegistrationOtpRequest("reg-1", email));
            assertHasEmailViolation("VerifyRegistrationOtpRequest", email,
                    new VerifyRegistrationOtpRequest("reg-1", email, "123456"));
        }
    }

    @Test
    void documentsIntentionalBackendOnlyAcceptances() {
        for (String email : BACKEND_ONLY_ACCEPTED) {
            assertNoEmailViolation("LoginRequest", email, new LoginRequest(email, "StrongPass123!"));
        }
    }

    @Test
    void rejectsMixedEmailAndSmsRegistrationAndAllowsPhoneOnlyOrEmailWithOptionalPhone() {
        RegisterRequest mixedSms = new RegisterRequest(
                "unverified@example.com", "StrongPass123!", "Sokha SMS", "+855 12 345 678",
                UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        );
        Set<ConstraintViolation<RegisterRequest>> mixedViolations = validator.validate(mixedSms);
        assertThat(mixedViolations).anyMatch(v -> v.getPropertyPath().toString().equals("email"));

        RegisterRequest mixedSmsMissingPhone = new RegisterRequest(
                "unverified@example.com", "StrongPass123!", "Sokha SMS", null,
                UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        );
        Set<ConstraintViolation<RegisterRequest>> missingPhoneViolations = validator.validate(mixedSmsMissingPhone);
        assertThat(missingPhoneViolations).anyMatch(v -> v.getPropertyPath().toString().equals("email"));
        assertThat(missingPhoneViolations).anyMatch(v -> v.getPropertyPath().toString().equals("phone"));

        assertNoEmailViolation("PhoneOnlySMS", null, new RegisterRequest(
                null, "StrongPass123!", "Sokha SMS", "+855 12 345 678",
                UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ));
        assertNoEmailViolation("PhoneOnlyNullChannel", null, new RegisterRequest(
                null, "StrongPass123!", "Sokha SMS", "012 345 678",
                UserRole.ENTREPRENEUR, "km", null
        ));
        assertNoEmailViolation("EmailWithOptionalPhone", "owner@example.com", new RegisterRequest(
                "owner@example.com", "StrongPass123!", "Sokha Email", "012345678",
                UserRole.ENTREPRENEUR, "km", OtpChannel.EMAIL
        ));
    }

    private <T> void assertNoEmailViolation(String dtoName, String email, T dto) {
        Set<ConstraintViolation<T>> violations = validator.validate(dto);
        assertThat(violations)
                .as("%s should accept valid email <%s>", dtoName, email)
                .isEmpty();
    }

    private <T> void assertHasEmailViolation(String dtoName, String email, T dto) {
        Set<ConstraintViolation<T>> violations = validator.validate(dto);
        assertThat(violations)
                .as("%s should reject invalid email <%s>", dtoName, email)
                .anyMatch(v -> v.getPropertyPath().toString().equals("email"));
    }
}
