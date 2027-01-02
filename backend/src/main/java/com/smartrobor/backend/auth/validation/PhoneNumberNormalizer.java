package com.smartrobor.backend.auth.validation;

import com.smartrobor.backend.common.exception.BadRequestException;
import java.util.Optional;
import java.util.regex.Pattern;

/**
 * Normalizes Cambodian phone numbers into PlasGate's canonical international
 * format without a leading '+' (e.g., {@code 85512345678} or {@code 855961234567}).
 */
public final class PhoneNumberNormalizer {

    // Matches 855 followed by an 8- or 9-digit Cambodian subscriber number (no trunk 0).
    private static final Pattern CANONICAL_PATTERN = Pattern.compile("^855[1-9]\\d{7,8}$");
    private static final Pattern SEPARATORS_PATTERN = Pattern.compile("[\\s\\-().]");

    private PhoneNumberNormalizer() {
    }

    public static Optional<String> tryNormalize(String raw) {
        if (raw == null || raw.isBlank()) {
            return Optional.empty();
        }
        String cleaned = SEPARATORS_PATTERN.matcher(raw.trim()).replaceAll("");
        if (cleaned.startsWith("+")) {
            cleaned = cleaned.substring(1);
        }
        if (cleaned.isEmpty() || !cleaned.chars().allMatch(Character::isDigit)) {
            return Optional.empty();
        }

        if (cleaned.startsWith("8550")) {
            // Strip redundant trunk 0 after country code (e.g., +855 012 345 678).
            cleaned = "855" + cleaned.substring(4);
        } else if (cleaned.startsWith("0")) {
            cleaned = "855" + cleaned.substring(1);
        }

        if (!CANONICAL_PATTERN.matcher(cleaned).matches()) {
            return Optional.empty();
        }
        return Optional.of(cleaned);
    }

    public static String normalize(String raw) {
        return tryNormalize(raw)
                .orElseThrow(() -> new BadRequestException("Enter a valid Cambodian phone number"));
    }

    public static boolean isValid(String raw) {
        return tryNormalize(raw).isPresent();
    }

    /** Returns a masked representation safe for operational logs (e.g., {@code 855****5678}). */
    public static String mask(String canonicalOrRaw) {
        String value = tryNormalize(canonicalOrRaw).orElse(canonicalOrRaw);
        if (value == null || value.length() < 6) {
            return "***";
        }
        return value.substring(0, 3) + "****" + value.substring(value.length() - 4);
    }
}
