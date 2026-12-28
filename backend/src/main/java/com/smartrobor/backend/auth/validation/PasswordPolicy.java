package com.smartrobor.backend.auth.validation;

import com.smartrobor.backend.common.exception.BadRequestException;
import java.nio.charset.StandardCharsets;

/**
 * Shared password rules aligned with Spring Security's BCrypt 72 UTF-8 byte limit.
 * Password values are never trimmed or silently truncated.
 */
public final class PasswordPolicy {

    public static final int MIN_CHARACTERS = 8;
    public static final int MAX_UTF8_BYTES = 72;

    private PasswordPolicy() {
    }

    public static int utf8ByteLength(String password) {
        if (password == null) {
            return 0;
        }
        return password.getBytes(StandardCharsets.UTF_8).length;
    }

    public static boolean exceedsMaxUtf8Bytes(String password) {
        return password != null && utf8ByteLength(password) > MAX_UTF8_BYTES;
    }

    /**
     * Enforces minimum character length and maximum UTF-8 byte length before BCrypt hashing
     * so Khmer and multibyte Unicode passwords cannot trigger BCrypt IllegalArgumentException.
     */
    public static void validateForRegistration(String password) {
        if (password == null || password.isBlank()) {
            throw new BadRequestException("Password is required");
        }
        if (password.length() < MIN_CHARACTERS) {
            throw new BadRequestException("Password must be at least " + MIN_CHARACTERS + " characters");
        }
        if (exceedsMaxUtf8Bytes(password)) {
            throw new BadRequestException("Password must not exceed " + MAX_UTF8_BYTES + " UTF-8 bytes");
        }
    }
}
