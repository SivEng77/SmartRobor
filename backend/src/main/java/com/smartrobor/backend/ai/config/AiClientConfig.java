package com.smartrobor.backend.ai.config;

import java.net.http.HttpClient;
import java.time.Duration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * Configures a dedicated RestClient for the SmartRobor FastAPI AI microservice with bounded
 * connect/read timeouts so slow or offline AI calls never block Spring Boot worker threads indefinitely.
 */
@Configuration
public class AiClientConfig {

    @Bean("aiServiceRestClient")
    public RestClient aiServiceRestClient(AiServiceProperties properties) {
        int connectMs = Math.max(500, properties.getConnectTimeoutMs());
        int readMs = Math.max(1000, properties.getReadTimeoutMs());
        String baseUrl = normalizeBaseUrl(properties.getBaseUrl());

        HttpClient jdkClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofMillis(connectMs))
                .build();

        JdkClientHttpRequestFactory requestFactory = new JdkClientHttpRequestFactory(jdkClient);
        requestFactory.setReadTimeout(Duration.ofMillis(readMs));

        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(requestFactory)
                .defaultHeader(HttpHeaders.ACCEPT, MediaType.APPLICATION_JSON_VALUE)
                .build();
    }

    private String normalizeBaseUrl(String rawUrl) {
        String url = (rawUrl == null || rawUrl.isBlank()) ? "http://127.0.0.1:8172" : rawUrl.trim();
        return url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
    }
}
