package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.model.OtpChannel;

public record RegisterOtpResponse(
        String registrationId,
        String email,
        String phone,
        OtpChannel channel,
        int expiresInSeconds,
        int resendCooldownSeconds
) {

    /** Backwards-compatible constructor for email OTP responses. */
    public RegisterOtpResponse(
            String registrationId,
            String email,
            int expiresInSeconds,
            int resendCooldownSeconds
    ) {
        this(registrationId, email, null, OtpChannel.EMAIL, expiresInSeconds, resendCooldownSeconds);
    }
}
