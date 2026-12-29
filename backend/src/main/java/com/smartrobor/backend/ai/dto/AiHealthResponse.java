package com.smartrobor.backend.ai.dto;

public record AiHealthResponse(
        String status,
        String engine,
        String message
) {
}
