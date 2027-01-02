package com.smartrobor.backend.auth.service;

/** Outbound SMS OTP delivery port (backed by MockSmsOtpSender or PlasGateSmsOtpSender). */
public interface SmsOtpSender {

    void sendRegistrationOtp(
            String canonicalPhone,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    );

    void sendPasswordResetOtp(
            String canonicalPhone,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    );
}
