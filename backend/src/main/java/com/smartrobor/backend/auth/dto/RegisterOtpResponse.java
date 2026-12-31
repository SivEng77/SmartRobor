package com.smartrobor.backend.auth.dto;

public record RegisterOtpResponse(
        String registrationId,
        String email,
        int expiresInSeconds,
        int resendCooldownSeconds
) {
}
