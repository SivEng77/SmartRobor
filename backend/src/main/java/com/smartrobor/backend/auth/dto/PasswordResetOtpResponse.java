package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.model.OtpChannel;

public record PasswordResetOtpResponse(
        String resetId,
        String email,
        String phone,
        OtpChannel channel,
        int expiresInSeconds,
        int resendCooldownSeconds
) {

    /** Backwards-compatible constructor for email password-reset responses. */
    public PasswordResetOtpResponse(
            String resetId,
            String email,
            int expiresInSeconds,
            int resendCooldownSeconds
    ) {
        this(resetId, email, null, OtpChannel.EMAIL, expiresInSeconds, resendCooldownSeconds);
    }
}
