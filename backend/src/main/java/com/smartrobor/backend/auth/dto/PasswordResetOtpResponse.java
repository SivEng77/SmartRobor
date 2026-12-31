package com.smartrobor.backend.auth.dto;

public record PasswordResetOtpResponse(
        String resetId,
        String email,
        int expiresInSeconds,
        int resendCooldownSeconds
) {
}
