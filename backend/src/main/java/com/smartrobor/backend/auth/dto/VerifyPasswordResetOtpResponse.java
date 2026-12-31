package com.smartrobor.backend.auth.dto;

public record VerifyPasswordResetOtpResponse(
        String resetId,
        String email,
        String resetToken,
        int resetTokenExpiresInSeconds
) {
}
