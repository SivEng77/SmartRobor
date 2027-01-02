package com.smartrobor.backend.auth.config;

import lombok.Getter;
import lombok.Setter;
import org.springframework.boot.context.properties.ConfigurationProperties;

/** PlasGate Cambodia SMS OTP configuration (defaults to safe local mock mode). */
@Getter
@Setter
@ConfigurationProperties(prefix = "app.auth.sms")
public class PlasGateSmsProperties {

    private String deliveryMode = "mock";
    private String plasgateBaseUrl = "https://cloudapi.plasgate.com";
    private String plasgateSendPath = "/rest/send";
    private String privateKey = "";
    private String secret = "";
    private String sender = "SmartRobor";
    private int connectTimeoutMs = 5000;
    private int readTimeoutMs = 10000;
}
