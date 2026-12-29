package com.smartrobor.backend.ai.config;

import java.net.URI;
import java.net.http.HttpClient;
import java.time.Duration;
import java.util.Locale;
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
        String baseUrl = normalizeAndValidateBaseUrl(properties.getBaseUrl());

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

    private String normalizeAndValidateBaseUrl(String rawUrl) {
        String url = (rawUrl == null || rawUrl.isBlank()) ? "http://127.0.0.1:8172" : rawUrl.trim();
        String normalized = url.endsWith("/") ? url.substring(0, url.length() - 1) : url;

        // Fail fast on malformed URIs or non-RFC-1123 hostnames (e.g. Docker names with underscores
        // like 'ai_service', which java.net.URI parses with host=null and breaks JDK HttpClient).
        URI parsed = URI.create(normalized);
        String scheme = parsed.getScheme() != null ? parsed.getScheme().toLowerCase(Locale.ROOT) : "";
        if ((!"http".equals(scheme) && !"https".equals(scheme)) || parsed.getHost() == null || parsed.getHost().isBlank()) {
            throw new IllegalStateException(
                    "AI_SERVICE_URL (app.ai.base-url) must be a valid http(s) URI with an RFC-1123 host "
                            + "(use hyphens instead of underscores in Docker service names, e.g. 'http://ai-service:8172')"
            );
        }
        return normalized;
    }
}
