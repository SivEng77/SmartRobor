package com.smartrobor.backend;

import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.auth.config.PlasGateSmsProperties;
import com.smartrobor.backend.common.config.CorsProperties;
import com.smartrobor.backend.security.JwtProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;

@SpringBootApplication
@EnableConfigurationProperties({
        JwtProperties.class,
        CorsProperties.class,
        AiServiceProperties.class,
        AuthOtpProperties.class,
        PlasGateSmsProperties.class
})
public class BackendApplication {

    public static void main(String[] args) {
        SpringApplication.run(BackendApplication.class, args);
    }
}
