package com.smartrobor.backend.auth.service;

public interface EmailOtpSender {

    void sendRegistrationOtp(
            String recipientEmail,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    );

    void sendPasswordResetOtp(
            String recipientEmail,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    );
}
