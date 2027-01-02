package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.model.OtpChannel;

public record VerifyPasswordResetOtpResponse(
        String resetId,
        String email,
        String phone,
        OtpChannel channel,
        String resetToken,
        int resetTokenExpiresInSeconds
) {

    /** Backwards-compatible constructor for email password-reset verification responses. */
    public VerifyPasswordResetOtpResponse(
            String resetId,
            String email,
            String resetToken,
            int resetTokenExpiresInSeconds
    ) {
        this(resetId, email, null, OtpChannel.EMAIL, resetToken, resetTokenExpiresInSeconds);
    }
}
