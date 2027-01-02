package com.smartrobor.backend.auth.service;

import com.smartrobor.backend.auth.validation.PhoneNumberNormalizer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/** Safe local/test SMS sender that never calls PlasGate or spends credits. */
@Component
@ConditionalOnProperty(name = "app.auth.sms.delivery-mode", havingValue = "mock", matchIfMissing = true)
public class MockSmsOtpSender implements SmsOtpSender {

    private static final Logger log = LoggerFactory.getLogger(MockSmsOtpSender.class);

    @Override
    public void sendRegistrationOtp(
            String canonicalPhone,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        // Never log plaintext OTPs or full phone numbers.
        log.info("Mock SMS registration OTP suppressed for {}", PhoneNumberNormalizer.mask(canonicalPhone));
    }

    @Override
    public void sendPasswordResetOtp(
            String canonicalPhone,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        log.info("Mock SMS password reset OTP suppressed for {}", PhoneNumberNormalizer.mask(canonicalPhone));
    }
}
