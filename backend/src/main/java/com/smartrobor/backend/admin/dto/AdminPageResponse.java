package com.smartrobor.backend.admin.dto;

import java.util.List;
import java.util.Map;

public record AdminPageResponse<T>(
        List<T> items,
        long totalElements,
        int page,
        int size,
        Map<String, Object> metrics
) {
}
