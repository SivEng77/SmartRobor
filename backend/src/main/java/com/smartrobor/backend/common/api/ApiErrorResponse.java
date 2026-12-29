package com.smartrobor.backend.common.api;

import com.fasterxml.jackson.annotation.JsonInclude;
import java.time.Instant;
import java.util.Map;

/**
 * Standard error payload returned by GlobalExceptionHandler and security entry points.
 */
@JsonInclude(JsonInclude.Include.NON_EMPTY)
public record ApiErrorResponse(
        int status,
        String error,
        String message,
        Map<String, String> fieldErrors,
        String path,
        Instant timestamp
) {
    public static ApiErrorResponse of(int status, String error, String message, String path) {
        return new ApiErrorResponse(status, error, message, null, path, Instant.now());
    }

    public static ApiErrorResponse ofValidation(
            int status,
            String error,
            String message,
            Map<String, String> fieldErrors,
            String path
    ) {
        return new ApiErrorResponse(status, error, message, fieldErrors, path, Instant.now());
    }
}
