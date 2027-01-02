package com.smartrobor.backend.auth.validation;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.smartrobor.backend.common.exception.BadRequestException;
import org.junit.jupiter.api.Test;

class PhoneNumberNormalizerTest {

    @Test
    void normalizesSupportedCambodianFormatsToPlasGateCanonicalDigits() {
        assertThat(PhoneNumberNormalizer.normalize("012345678")).isEqualTo("85512345678");
        assertThat(PhoneNumberNormalizer.normalize("012 345 678")).isEqualTo("85512345678");
        assertThat(PhoneNumberNormalizer.normalize("+855 12-345-678")).isEqualTo("85512345678");
        assertThat(PhoneNumberNormalizer.normalize("+855 (012) 345 678")).isEqualTo("85512345678");
        assertThat(PhoneNumberNormalizer.normalize("855012345678")).isEqualTo("85512345678");
        assertThat(PhoneNumberNormalizer.normalize("096 123 4567")).isEqualTo("855961234567");
        assertThat(PhoneNumberNormalizer.normalize("+855961234567")).isEqualTo("855961234567");
    }

    @Test
    void rejectsMalformedOrNonCambodianNumbers() {
        for (String invalid : new String[]{
                null,
                "",
                "   ",
                "12345",
                "0012345678",
                "+1 415 555 2671",
                "+855 00 123 456",
                "855123456",
                "8551234567890",
                "012abc678",
                "owner@example.com"
        }) {
            assertThat(PhoneNumberNormalizer.isValid(invalid)).as("invalid=%s", invalid).isFalse();
            assertThatThrownBy(() -> PhoneNumberNormalizer.normalize(invalid))
                    .isInstanceOf(BadRequestException.class);
        }
    }

    @Test
    void masksPhoneNumbersForLogs() {
        assertThat(PhoneNumberNormalizer.mask("012 345 678")).isEqualTo("855****5678");
        assertThat(PhoneNumberNormalizer.mask("855961234567")).isEqualTo("855****4567");
        assertThat(PhoneNumberNormalizer.mask("12")).isEqualTo("***");
    }
}
