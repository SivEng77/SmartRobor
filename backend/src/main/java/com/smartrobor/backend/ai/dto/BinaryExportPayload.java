package com.smartrobor.backend.ai.dto;

/**
 * Binary document export returned by FastAPI V7/V7.1 export endpoints (DOCX, XLSX, JSON, PDF, PNG).
 */
public record BinaryExportPayload(
        byte[] content,
        String contentType,
        String filename
) {
}
