package com.smartrobor.backend.auth.config;

import lombok.Getter;
import lombok.Setter;
import org.springframework.boot.context.properties.ConfigurationProperties;

/** Auth email OTP settings. */
@Getter
@Setter
@ConfigurationProperties(prefix = "app.auth.otp")
public class AuthOtpProperties {

    private String deliveryMode = "smtp";
    private String fromAddress = "no-reply@smartrobor.local";
    private int expirySeconds = 180;
    private int registrationLifetimeSeconds = 900;
    private int resetTokenLifetimeSeconds = 300;
    private int resendCooldownSeconds = 30;
    private int maxAttempts = 5;
    private boolean requireForDirectRegister = true;
    private boolean cleanupEnabled = true;
    private long cleanupIntervalMs = 300_000L;

    /** Legacy test defaults (direct register allowed). */
    public static AuthOtpProperties directRegisterAllowedDefaults() {
        AuthOtpProperties properties = new AuthOtpProperties();
        properties.setDeliveryMode("noop");
        properties.setRequireForDirectRegister(false);
        properties.setCleanupEnabled(false);
        return properties;
    }
}
