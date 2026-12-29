package com.smartrobor.backend.auth.validation;

import static org.assertj.core.api.Assertions.assertThat;

import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.model.UserRole;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import jakarta.validation.ValidatorFactory;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

/**
 * Verifies Jakarta Bean Validation on RegisterRequest enforces BCrypt's 72 UTF-8 byte ceiling
 * for English, Khmer, and mixed Unicode passwords without trimming or truncation.
 */
class RegisterRequestPasswordValidationTest {

    private static ValidatorFactory validatorFactory;
    private static Validator validator;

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
    void acceptsValidEnglishKhmerMixedUnicodeAndExact72Utf8BytePasswords() {
        String english = "StrongPass123!";
        String khmer = "សួស្តីកម្ពុជា១២៣"; // 16 chars, 48 UTF-8 bytes
        String mixedUnicode = "សួស្តីPass123!😊"; // Khmer + ASCII + 4-byte emoji
        String exact72Ascii = "a".repeat(72);
        String exact72Khmer = "ក".repeat(24); // 24 * 3 = 72 UTF-8 bytes

        assertThat(exact72Ascii.getBytes(StandardCharsets.UTF_8)).hasSize(72);
        assertThat(exact72Khmer.getBytes(StandardCharsets.UTF_8)).hasSize(72);

        for (String password : new String[]{english, khmer, mixedUnicode, exact72Ascii, exact72Khmer}) {
            Set<ConstraintViolation<RegisterRequest>> violations = validator.validate(requestWithPassword(password));
            assertThat(violations).as("Expected valid password: %s", password).isEmpty();
        }
    }

    @Test
    void rejectsShortNullBlankAndOver72Utf8BytePasswords() {
        String shortAscii = "1234567";
        String shortKhmer = "ក".repeat(7); // 21 bytes, but below 8-character minimum
        String over72Ascii = "a".repeat(73);
        String over72Khmer = "ក".repeat(25); // 25 * 3 = 75 UTF-8 bytes
        String over72Emoji = "a".repeat(69) + "😊"; // 69 + 4 = 73 UTF-8 bytes

        for (String invalid : new String[]{null, "", "        ", shortAscii, shortKhmer, over72Ascii, over72Khmer, over72Emoji}) {
            Set<ConstraintViolation<RegisterRequest>> violations = validator.validate(requestWithPassword(invalid));
            assertThat(violations)
                    .as("Expected validation failure for password")
                    .anyMatch(v -> v.getPropertyPath().toString().equals("password"));
        }
    }

    private RegisterRequest requestWithPassword(String password) {
        return new RegisterRequest(
                "visal@smartrobor.test",
                password,
                "Chun Rattnakvisal",
                null,
                UserRole.ENTREPRENEUR,
                "km"
        );
    }
}
