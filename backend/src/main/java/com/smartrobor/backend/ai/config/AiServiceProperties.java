package com.smartrobor.backend.ai.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "app.ai")
public class AiServiceProperties {

    private boolean enabled = true;
    private String baseUrl = "http://127.0.0.1:8172";
    private int connectTimeoutMs = 3000;
    private int readTimeoutMs = 10000;
    // Extended read timeout for LLM-assisted chat, 17-section plan generation, and binary document exports.
    private int longReadTimeoutMs = 45000;
    // Conservative default freshness window (days) for verified local market benchmarks pending
    // formal project-owner / thesis policy confirmation; stale rows are never labeled AVAILABLE.
    private int benchmarkMaxAgeDays = 365;

    public boolean isEnabled() {
        return enabled;
    }

    public void setEnabled(boolean enabled) {
        this.enabled = enabled;
    }

    public String getBaseUrl() {
        return baseUrl;
    }

    public void setBaseUrl(String baseUrl) {
        this.baseUrl = baseUrl;
    }

    public int getConnectTimeoutMs() {
        return connectTimeoutMs;
    }

    public void setConnectTimeoutMs(int connectTimeoutMs) {
        this.connectTimeoutMs = connectTimeoutMs;
    }

    public int getReadTimeoutMs() {
        return readTimeoutMs;
    }

    public void setReadTimeoutMs(int readTimeoutMs) {
        this.readTimeoutMs = readTimeoutMs;
    }

    public int getLongReadTimeoutMs() {
        return longReadTimeoutMs;
    }

    public void setLongReadTimeoutMs(int longReadTimeoutMs) {
        this.longReadTimeoutMs = longReadTimeoutMs;
    }

    public int getBenchmarkMaxAgeDays() {
        return benchmarkMaxAgeDays;
    }

    public void setBenchmarkMaxAgeDays(int benchmarkMaxAgeDays) {
        this.benchmarkMaxAgeDays = benchmarkMaxAgeDays;
    }
}
