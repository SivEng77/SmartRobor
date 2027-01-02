package com.smartrobor.backend.auth.service;

import com.smartrobor.backend.auth.config.PlasGateSmsProperties;
import com.smartrobor.backend.auth.validation.PhoneNumberNormalizer;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import java.math.BigInteger;
import java.net.SocketTimeoutException;
import java.net.URI;
import java.net.http.HttpTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.util.UriComponentsBuilder;
import tools.jackson.core.StreamReadFeature;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.ObjectReader;

/**
 * PlasGate Cambodia REST API SMS sender ({@code POST /rest/send?private_key=...}
 * with {@code X-Secret} header and JSON body {@code {sender, to, content}}).
 *
 * <p><b>Response contract &amp; limitation:</b> Official public PlasGate docs
 * ({@code https://support.plasgate.com/article/api-overview}) publish the request
 * contract, but do not openly publish an exhaustive single-send {@code /rest/send}
 * JSON response schema outside the authenticated portal. Therefore this sender
 * fails closed:
 * <ul>
 *   <li>HTTP 200 alone, empty/whitespace bodies, HTML pages, malformed JSON,
 *       duplicate JSON keys (root, nested objects, arrays, and escaped equivalents),
 *       trailing tokens, and undocumented plain-text bodies (including {@code "OK"})
 *       are rejected before interpretation via a locally scoped Jackson 3 reader.</li>
 *   <li>Unverified Jasmin string responses (for example {@code "data": "Success \"&lt;id&gt;\""}
 *       or {@code "data": "Success false"}) are rejected rather than assumed valid
 *       for PlasGate.</li>
 *   <li>Tracking IDs ({@code queue_id}, {@code message_id}, etc.) and
 *       {@code message_count}/{@code messageCount} are validated as metadata only
 *       and never independently establish acceptance; only non-contradictory explicit
 *       positive indicators ({@code success: true} or allowlisted {@code status})
 *       count as provisional gateway acceptance pending live UAT schema confirmation.</li>
 *   <li>Gateway acceptance means the provider accepted the request synchronously;
 *       actual handset delivery is asynchronous and unconfirmed here.</li>
 * </ul>
 * No automatic retries are performed to avoid duplicate SMS sends or credit spend.
 */
@Component
@ConditionalOnProperty(name = "app.auth.sms.delivery-mode", havingValue = "plasgate")
public class PlasGateSmsOtpSender implements SmsOtpSender {

    private static final Logger log = LoggerFactory.getLogger(PlasGateSmsOtpSender.class);
    private static final MediaType APPLICATION_JSON_UTF8 = new MediaType("application", "json", StandardCharsets.UTF_8);
    private static final String GENERIC_ERROR_MESSAGE =
            "Unable to send verification SMS right now. Please try again.";

    private static final Set<String> TRACKING_ID_KEYS = Set.of(
            "queue_id", "queueId", "message_id", "messageId", "msg_id", "batch_id", "batchId"
    );
    private static final Set<String> MESSAGE_COUNT_KEYS = Set.of(
            "message_count", "messageCount"
    );
    private static final Set<String> CODE_KEYS = Set.of(
            "code", "status_code", "statusCode"
    );
    private static final Set<String> ERROR_CODE_KEYS = Set.of(
            "error_code", "errorCode"
    );
    private static final Set<String> POSITIVE_STATUSES = Set.of(
            "queued", "accepted", "sent", "ok", "success"
    );
    private static final Set<String> NEGATIVE_STATUSES = Set.of(
            "error", "failed", "fail", "rejected", "denied", "invalid", "unauthorized", "forbidden",
            "cancelled", "canceled", "undeliverable", "undelivered", "expired", "blocked",
            "unsubscribed", "timeout", "timed_out", "aborted"
    );
    private static final Set<String> FALSY_SUCCESS_STRINGS = Set.of(
            "false", "0", "no", "off", "fail", "failed", "error"
    );
    private static final Set<String> PLACEHOLDER_TRACKING_IDS = Set.of(
            "null", "none", "nil", "na", "n/a", "undefined", "nan", "false", "true",
            "invalid", "error", "failed", "unknown"
    );
    private static final Pattern VALID_TRACKING_ID_PATTERN = Pattern.compile("^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$");
    private static final Pattern ALL_ZERO_PATTERN = Pattern.compile("^0+$");
    private static final Pattern INTEGER_STRING_PATTERN = Pattern.compile("^[+-]?\\d+$");
    private static final BigInteger HTTP_SUCCESS_MIN = BigInteger.valueOf(200L);
    private static final BigInteger HTTP_SUCCESS_MAX = BigInteger.valueOf(299L);
    private static final BigInteger HTTP_REDIRECT_MIN = BigInteger.valueOf(300L);

    private enum FailureCategory {
        MISSING_CONFIG,
        HTTP_BAD_REQUEST,
        HTTP_UNAUTHORIZED,
        HTTP_FORBIDDEN,
        HTTP_RATE_LIMITED,
        HTTP_CLIENT_ERROR,
        HTTP_SERVER_ERROR,
        HTTP_ERROR,
        NETWORK_TIMEOUT,
        NETWORK_CONNECTION_ERROR,
        EMPTY_RESPONSE,
        INVALID_JSON_RESPONSE,
        UNEXPECTED_RESPONSE_FORMAT,
        GATEWAY_ERROR_PAYLOAD,
        UNCONFIRMED_RESPONSE
    }

    private final RestClient restClient;
    private final PlasGateSmsProperties properties;
    private final ObjectReader strictResponseReader;

    public PlasGateSmsOtpSender(
            @Qualifier("plasGateRestClient") RestClient restClient,
            PlasGateSmsProperties properties,
            ObjectMapper objectMapper
    ) {
        this.restClient = restClient;
        this.properties = properties;
        // Locally scoped strict reader so global Spring Boot ObjectMapper behavior is unchanged.
        // Rejects duplicate JSON keys at stream and tree level before later values can overwrite
        // earlier failures, and rejects trailing tokens after the root JSON object.
        this.strictResponseReader = objectMapper.reader()
                .with(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
                .with(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
                .with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);
    }

    @Override
    public void sendRegistrationOtp(
            String canonicalPhone,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        boolean isKhmer = "km".equalsIgnoreCase(languagePreference);
        int expiryMinutes = Math.max(1, (int) Math.ceil(expirySeconds / 60.0));
        String content = isKhmer
                ? "SmartRobor: លេខកូដផ្ទៀងផ្ទាត់របស់អ្នកគឺ " + otpCode + " (ផុតកំណត់ក្នុង " + expiryMinutes + " នាទី)។"
                : "SmartRobor: Your verification code is " + otpCode + ". Expires in " + expiryMinutes + " min.";
        dispatch(canonicalPhone, content, "registration");
    }

    @Override
    public void sendPasswordResetOtp(
            String canonicalPhone,
            String fullName,
            String otpCode,
            String languagePreference,
            int expirySeconds
    ) {
        boolean isKhmer = "km".equalsIgnoreCase(languagePreference);
        int expiryMinutes = Math.max(1, (int) Math.ceil(expirySeconds / 60.0));
        String content = isKhmer
                ? "SmartRobor: លេខកូដកំណត់ពាក្យសម្ងាត់ថ្មីគឺ " + otpCode + " (ផុតកំណត់ក្នុង " + expiryMinutes + " នាទី)។"
                : "SmartRobor: Your password reset code is " + otpCode + ". Expires in " + expiryMinutes + " min.";
        dispatch(canonicalPhone, content, "password reset");
    }

    private void dispatch(String canonicalPhone, String content, String purpose) {
        String normalizedPhone = PhoneNumberNormalizer.normalize(canonicalPhone);
        String maskedPhone = PhoneNumberNormalizer.mask(normalizedPhone);
        String privateKey = requireConfigured(properties.getPrivateKey(), "PLASGATE_PRIVATE_KEY");
        String secret = requireConfigured(properties.getSecret(), "PLASGATE_SECRET");
        String sender = requireConfigured(properties.getSender(), "PLASGATE_SENDER");
        String baseUrl = requireConfigured(properties.getPlasgateBaseUrl(), "PLASGATE_BASE_URL");
        String sendPath = properties.getPlasgateSendPath() != null && !properties.getPlasgateSendPath().isBlank()
                ? properties.getPlasgateSendPath().trim()
                : "/rest/send";

        // Normalize single slash between base URL and path without losing query parameters.
        String trimmedBase = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) : baseUrl;
        String normalizedPath = sendPath.startsWith("/") ? sendPath : "/" + sendPath;
        URI targetUri = UriComponentsBuilder.fromUriString(trimmedBase + normalizedPath)
                .queryParam("private_key", privateKey)
                .build()
                .encode()
                .toUri();

        Map<String, String> payload = Map.of(
                "sender", sender,
                "to", normalizedPhone,
                "content", content
        );

        try {
            // Single attempt only (no retry) so ambiguous gateway responses cannot send duplicate SMS.
            String rawResponse = restClient.post()
                    .uri(targetUri)
                    .header("X-Secret", secret)
                    .contentType(APPLICATION_JSON_UTF8)
                    .body(payload)
                    .retrieve()
                    .body(String.class);
            verifyGatewayResponse(rawResponse, purpose, maskedPhone);
        } catch (RestClientResponseException ex) {
            // Never log provider response bodies, credentials, URLs, full phone numbers, or OTP content.
            int statusCode = ex.getStatusCode().value();
            FailureCategory category = classifyHttpStatus(statusCode);
            log.warn("PlasGate {} SMS rejected (category={}, httpStatus={}, to={})",
                    purpose, category, statusCode, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        } catch (ResourceAccessException ex) {
            FailureCategory category = isTimeoutException(ex)
                    ? FailureCategory.NETWORK_TIMEOUT
                    : FailureCategory.NETWORK_CONNECTION_ERROR;
            log.warn("PlasGate {} SMS transport failure (category={}, to={})",
                    purpose, category, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }
    }

    private void verifyGatewayResponse(String rawResponse, String purpose, String maskedPhone) {
        if (rawResponse == null || rawResponse.isBlank()) {
            log.warn("PlasGate {} SMS unconfirmed (category={}, to={})",
                    purpose, FailureCategory.EMPTY_RESPONSE, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }

        String trimmed = rawResponse.trim();
        JsonNode node;
        try {
            // Strict local reader rejects duplicate keys (incl. escaped equivalents),
            // trailing tokens, malformed JSON, HTML pages, and plain-text bodies.
            node = strictResponseReader.readTree(trimmed);
        } catch (RuntimeException ex) {
            // Never log parser exception messages or raw provider bodies (could echo PII/secrets).
            log.warn("PlasGate {} SMS unconfirmed (category={}, to={})",
                    purpose, FailureCategory.INVALID_JSON_RESPONSE, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }

        if (node == null || !node.isObject()) {
            log.warn("PlasGate {} SMS unconfirmed (category={}, to={})",
                    purpose, FailureCategory.UNEXPECTED_RESPONSE_FORMAT, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }

        if (node.isEmpty()) {
            log.warn("PlasGate {} SMS unconfirmed (category={}, to={})",
                    purpose, FailureCategory.UNCONFIRMED_RESPONSE, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }

        // Inspect every present control field on root and nested data object before accepting.
        ResponseVerdict verdict = new ResponseVerdict();
        inspectControlObject(node, verdict);
        inspectDataField(node, verdict);

        // Precedence: explicit error > unconfirmed/contradictory > confirmed gateway acceptance.
        if (verdict.hasError) {
            log.warn("PlasGate {} SMS rejected (category={}, to={})",
                    purpose, FailureCategory.GATEWAY_ERROR_PAYLOAD, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }

        if (verdict.hasUnconfirmed || !verdict.hasPositiveAcceptance) {
            log.warn("PlasGate {} SMS unconfirmed (category={}, to={})",
                    purpose, FailureCategory.UNCONFIRMED_RESPONSE, maskedPhone);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }

        // Logs gateway acceptance only; handset delivery is asynchronous and unconfirmed here.
        log.info("PlasGate {} SMS accepted by gateway (to={})", purpose, maskedPhone);
    }

    private void inspectControlObject(JsonNode obj, ResponseVerdict verdict) {
        inspectErrorField(obj, "error", verdict);
        inspectErrorField(obj, "errors", verdict);
        inspectErrorCodeFields(obj, verdict);
        inspectCodeFields(obj, verdict);
        inspectSuccessField(obj, verdict);
        inspectStatusField(obj, verdict);
        inspectTrackingIdFields(obj, verdict);
        inspectMessageCountFields(obj, verdict);
    }

    private void inspectDataField(JsonNode root, ResponseVerdict verdict) {
        if (!root.has("data") || root.get("data").isNull()) {
            return;
        }
        JsonNode dataNode = root.get("data");
        if (dataNode.isObject()) {
            inspectControlObject(dataNode, verdict);
            return;
        }
        if (dataNode.isString()) {
            String text = dataNode.asString("").trim().toLowerCase(Locale.ROOT);
            // Unverified Jasmin-style string data (e.g. "Success \"<uuid>\"" or "Success false")
            // is never accepted because public PlasGate docs do not confirm that contract.
            if (text.startsWith("error") || text.startsWith("fail") || text.contains("false")) {
                verdict.hasError = true;
            } else {
                verdict.hasUnconfirmed = true;
            }
            return;
        }
        if (dataNode.isBoolean() && !dataNode.asBoolean()) {
            verdict.hasError = true;
            return;
        }
        verdict.hasUnconfirmed = true;
    }

    private void inspectErrorField(JsonNode obj, String field, ResponseVerdict verdict) {
        if (!obj.hasNonNull(field)) {
            return;
        }
        JsonNode value = obj.get(field);
        if (value.isBoolean()) {
            if (value.asBoolean()) {
                verdict.hasError = true;
            }
        } else if (value.isString()) {
            if (!value.asString("").isBlank()) {
                verdict.hasError = true;
            }
        } else if (value.isArray() || value.isObject()) {
            if (!value.isEmpty()) {
                verdict.hasError = true;
            }
        } else if (value.isNumber()) {
            // Non-finite numbers (e.g. 1e400 -> Infinity) fail closed as errors without throwing JsonNodeException.
            if (isNonZeroNumber(value)) {
                verdict.hasError = true;
            }
        } else {
            verdict.hasError = true;
        }
    }

    private void inspectErrorCodeFields(JsonNode obj, ResponseVerdict verdict) {
        for (String key : ERROR_CODE_KEYS) {
            if (!obj.hasNonNull(key)) {
                continue;
            }
            JsonNode value = obj.get(key);
            if (value.isIntegralNumber() && value.bigIntegerValue().signum() == 0) {
                continue;
            }
            if (value.isString() && "0".equals(value.asString("").trim())) {
                continue;
            }
            verdict.hasError = true;
        }
    }

    private void inspectCodeFields(JsonNode obj, ResponseVerdict verdict) {
        for (String key : CODE_KEYS) {
            if (!obj.has(key)) {
                continue;
            }
            JsonNode value = obj.get(key);
            if (value == null || value.isNull()) {
                verdict.hasUnconfirmed = true;
                continue;
            }
            if (value.isIntegralNumber()) {
                // BigInteger prevents Jackson 3 overflow exceptions on out-of-range numeric codes.
                BigInteger code = value.bigIntegerValue();
                if (!isSuccessCode(code)) {
                    verdict.hasError = true;
                }
                continue;
            }
            if (value.isString()) {
                String trimmed = value.asString("").trim();
                if (trimmed.isEmpty()) {
                    verdict.hasUnconfirmed = true;
                } else if (INTEGER_STRING_PATTERN.matcher(trimmed).matches()) {
                    try {
                        BigInteger code = new BigInteger(trimmed);
                        if (!isSuccessCode(code)) {
                            verdict.hasError = true;
                        }
                    } catch (NumberFormatException ex) {
                        verdict.hasError = true;
                    }
                } else {
                    // Non-numeric code strings (for example "ERR_AUTH") are treated as failures.
                    verdict.hasError = true;
                }
                continue;
            }
            verdict.hasUnconfirmed = true;
        }
    }

    private boolean isSuccessCode(BigInteger code) {
        return code.signum() == 0
                || (code.compareTo(HTTP_SUCCESS_MIN) >= 0 && code.compareTo(HTTP_SUCCESS_MAX) <= 0);
    }

    private void inspectSuccessField(JsonNode obj, ResponseVerdict verdict) {
        if (!obj.has("success")) {
            return;
        }
        JsonNode value = obj.get("success");
        if (value == null || value.isNull()) {
            verdict.hasUnconfirmed = true;
            return;
        }
        if (value.isBoolean()) {
            if (value.asBoolean()) {
                verdict.hasPositiveAcceptance = true;
            } else {
                verdict.hasError = true;
            }
            return;
        }
        if (value.isString()) {
            String normalized = value.asString("").trim().toLowerCase(Locale.ROOT);
            if (FALSY_SUCCESS_STRINGS.contains(normalized)) {
                verdict.hasError = true;
            } else {
                // Reject undocumented string values like "true" or "1" as unconfirmed.
                verdict.hasUnconfirmed = true;
            }
            return;
        }
        if (value.isIntegralNumber()) {
            if (value.bigIntegerValue().signum() == 0) {
                verdict.hasError = true;
            } else {
                verdict.hasUnconfirmed = true;
            }
            return;
        }
        verdict.hasUnconfirmed = true;
    }

    private void inspectStatusField(JsonNode obj, ResponseVerdict verdict) {
        if (!obj.has("status")) {
            return;
        }
        JsonNode value = obj.get("status");
        if (value == null || value.isNull()) {
            verdict.hasUnconfirmed = true;
            return;
        }
        if (value.isString()) {
            String normalized = value.asString("").trim().toLowerCase(Locale.ROOT);
            if (normalized.isEmpty()) {
                verdict.hasUnconfirmed = true;
            } else if (POSITIVE_STATUSES.contains(normalized)) {
                verdict.hasPositiveAcceptance = true;
            } else if (NEGATIVE_STATUSES.contains(normalized)) {
                verdict.hasError = true;
            } else if (INTEGER_STRING_PATTERN.matcher(normalized).matches()) {
                try {
                    BigInteger statusCode = new BigInteger(normalized);
                    if (statusCode.signum() < 0 || statusCode.compareTo(HTTP_REDIRECT_MIN) >= 0) {
                        verdict.hasError = true;
                    } else {
                        verdict.hasUnconfirmed = true;
                    }
                } catch (NumberFormatException ex) {
                    verdict.hasError = true;
                }
            } else {
                // Any unknown status (for example "pending" or "processing") blocks acceptance.
                verdict.hasUnconfirmed = true;
            }
            return;
        }
        if (value.isIntegralNumber()) {
            BigInteger statusCode = value.bigIntegerValue();
            if (statusCode.signum() < 0 || statusCode.compareTo(HTTP_REDIRECT_MIN) >= 0) {
                verdict.hasError = true;
            } else {
                verdict.hasUnconfirmed = true;
            }
            return;
        }
        verdict.hasUnconfirmed = true;
    }

    private void inspectTrackingIdFields(JsonNode obj, ResponseVerdict verdict) {
        for (String key : TRACKING_ID_KEYS) {
            if (!obj.has(key)) {
                continue;
            }
            if (!isValidTrackingIdValue(obj.get(key))) {
                // Placeholder, zero, empty, null, or wrongly typed tracking IDs fail closed.
                verdict.hasUnconfirmed = true;
            }
            // Valid tracking metadata alone never establishes gateway acceptance without an
            // independent positive indicator (e.g. success: true or allowlisted status).
        }
    }

    private void inspectMessageCountFields(JsonNode obj, ResponseVerdict verdict) {
        for (String key : MESSAGE_COUNT_KEYS) {
            if (!obj.has(key)) {
                continue;
            }
            JsonNode value = obj.get(key);
            if (value == null || value.isNull()) {
                verdict.hasUnconfirmed = true;
                continue;
            }
            if (value.isIntegralNumber()) {
                // Zero or negative count indicates no SMS was accepted by the gateway.
                // Positive integers remain metadata only and never set hasPositiveAcceptance.
                if (value.bigIntegerValue().signum() <= 0) {
                    verdict.hasError = true;
                }
                continue;
            }
            if (value.isString()) {
                String trimmed = value.asString("").trim();
                if (INTEGER_STRING_PATTERN.matcher(trimmed).matches()) {
                    try {
                        if (new BigInteger(trimmed).signum() <= 0) {
                            verdict.hasError = true;
                        } else {
                            // Reject ambiguous string-encoded positive counts.
                            verdict.hasUnconfirmed = true;
                        }
                    } catch (NumberFormatException ex) {
                        verdict.hasUnconfirmed = true;
                    }
                } else {
                    verdict.hasUnconfirmed = true;
                }
                continue;
            }
            if (value.isNumber()) {
                // Non-finite floats (e.g. 1e400) and non-integral floats (e.g. 1.5) fail closed.
                Integer signum = safeNumberSignum(value);
                if (signum == null) {
                    verdict.hasUnconfirmed = true;
                } else if (signum <= 0) {
                    verdict.hasError = true;
                } else {
                    verdict.hasUnconfirmed = true;
                }
                continue;
            }
            verdict.hasUnconfirmed = true;
        }
    }

    private boolean isValidTrackingIdValue(JsonNode value) {
        if (value == null || value.isNull()) {
            return false;
        }
        if (value.isIntegralNumber()) {
            return value.bigIntegerValue().signum() > 0;
        }
        if (value.isString()) {
            String raw = value.asString("");
            if (raw.isEmpty() || !raw.equals(raw.trim())) {
                return false;
            }
            if (!VALID_TRACKING_ID_PATTERN.matcher(raw).matches()) {
                return false;
            }
            if (ALL_ZERO_PATTERN.matcher(raw).matches()) {
                return false;
            }
            return !PLACEHOLDER_TRACKING_IDS.contains(raw.toLowerCase(Locale.ROOT));
        }
        return false;
    }

    private boolean isNonZeroNumber(JsonNode value) {
        Integer signum = safeNumberSignum(value);
        // Treat non-finite numbers (Infinity/NaN) as non-zero error values.
        return signum == null || signum != 0;
    }

    private Integer safeNumberSignum(JsonNode value) {
        try {
            return value.decimalValue().signum();
        } catch (RuntimeException ex) {
            return null;
        }
    }

    private static final class ResponseVerdict {
        private boolean hasError;
        private boolean hasUnconfirmed;
        private boolean hasPositiveAcceptance;
    }

    private FailureCategory classifyHttpStatus(int statusCode) {
        if (statusCode == 400) return FailureCategory.HTTP_BAD_REQUEST;
        if (statusCode == 401) return FailureCategory.HTTP_UNAUTHORIZED;
        if (statusCode == 403) return FailureCategory.HTTP_FORBIDDEN;
        if (statusCode == 429) return FailureCategory.HTTP_RATE_LIMITED;
        if (statusCode >= 400 && statusCode < 500) return FailureCategory.HTTP_CLIENT_ERROR;
        if (statusCode >= 500 && statusCode < 600) return FailureCategory.HTTP_SERVER_ERROR;
        return FailureCategory.HTTP_ERROR;
    }

    private boolean isTimeoutException(Throwable throwable) {
        Throwable current = throwable;
        while (current != null) {
            if (current instanceof SocketTimeoutException || current instanceof HttpTimeoutException) {
                return true;
            }
            current = current.getCause();
        }
        return false;
    }

    private String requireConfigured(String value, String envName) {
        if (value == null || value.isBlank()) {
            log.warn("PlasGate SMS rejected (category={}, missingEnv={})",
                    FailureCategory.MISSING_CONFIG, envName);
            throw new ServiceUnavailableException(GENERIC_ERROR_MESSAGE);
        }
        return value.trim();
    }
}
