package com.smartrobor.backend.auth.config;

import com.smartrobor.backend.auth.service.PasswordResetOtpService;
import com.smartrobor.backend.auth.service.RegistrationOtpService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.scheduling.annotation.Scheduled;

/** Scheduled cleanup for expired registration and reset OTPs. */
@Configuration
@EnableScheduling
@ConditionalOnProperty(name = "app.auth.otp.cleanup-enabled", havingValue = "true", matchIfMissing = true)
public class RegistrationOtpSchedulingConfig {

    private static final Logger log = LoggerFactory.getLogger(RegistrationOtpSchedulingConfig.class);

    private final RegistrationOtpService registrationOtpService;
    private final PasswordResetOtpService passwordResetOtpService;

    public RegistrationOtpSchedulingConfig(
            RegistrationOtpService registrationOtpService,
            PasswordResetOtpService passwordResetOtpService
    ) {
        this.registrationOtpService = registrationOtpService;
        this.passwordResetOtpService = passwordResetOtpService;
    }

    @Scheduled(fixedDelayString = "${app.auth.otp.cleanup-interval-ms:300000}")
    public void purgeExpiredPendingRegistrations() {
        int removedRegistrations = registrationOtpService.purgeExpiredRegistrations();
        int removedResets = passwordResetOtpService.purgeExpiredRequests();
        if (removedRegistrations > 0 || removedResets > 0) {
            log.info(
                    "Purged {} expired registration OTP record(s) and {} expired password reset OTP record(s)",
                    removedRegistrations,
                    removedResets
            );
        }
    }
}
