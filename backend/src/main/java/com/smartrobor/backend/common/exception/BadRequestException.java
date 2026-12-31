package com.smartrobor.backend.common.exception;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.http.HttpStatus;

public class BadRequestException extends ApiException {

    private final Map<String, String> fieldErrors;

    public BadRequestException(String message) {
        this(message, Map.of());
    }

    // Allows service-layer validation checks to return structured fieldErrors matching Bean Validation 400 payloads.
    public BadRequestException(String message, Map<String, String> fieldErrors) {
        super(HttpStatus.BAD_REQUEST, message);
        this.fieldErrors = (fieldErrors == null || fieldErrors.isEmpty())
                ? Map.of()
                : Collections.unmodifiableMap(new LinkedHashMap<>(fieldErrors));
    }

    public Map<String, String> getFieldErrors() {
        return fieldErrors;
    }
}
