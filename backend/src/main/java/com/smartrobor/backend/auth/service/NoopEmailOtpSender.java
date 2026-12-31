package com.smartrobor.backend.auth.service;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/** No-op OTP sender for automated tests. */
@Component
@ConditionalOnProperty(name = "app.auth.otp.delivery-mode", havingValue = "noop")
public class NoopEmailOtpSender implements EmailOtpSender {

    @Override
    public void sendRegistrationOtp(
            String recipientEmail,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        // Never log plaintext OTPs.
    }

    @Override
    public void sendPasswordResetOtp(
            String recipientEmail,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        // Never log plaintext OTPs.
    }
}
