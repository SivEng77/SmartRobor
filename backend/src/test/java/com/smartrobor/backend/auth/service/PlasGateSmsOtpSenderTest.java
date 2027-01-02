package com.smartrobor.backend.auth.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import com.smartrobor.backend.auth.config.PlasGateSmsProperties;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import java.io.IOException;
import java.net.ConnectException;
import java.net.SocketTimeoutException;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.client.ClientHttpRequest;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.test.web.client.ExpectedCount;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;
import tools.jackson.databind.ObjectMapper;

class PlasGateSmsOtpSenderTest {

    private static final String SEND_URL = "https://cloudapi.plasgate.com/rest/send?private_key=test-private-key";
    private static final MediaType JSON_UTF8 = new MediaType("application", "json", StandardCharsets.UTF_8);

    private MockRestServiceServer mockServer;
    private PlasGateSmsProperties properties;
    private PlasGateSmsOtpSender sender;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder();
        mockServer = MockRestServiceServer.bindTo(builder).build();
        properties = new PlasGateSmsProperties();
        properties.setDeliveryMode("plasgate");
        properties.setPlasgateBaseUrl("https://cloudapi.plasgate.com");
        properties.setPlasgateSendPath("/rest/send");
        properties.setPrivateKey("test-private-key");
        properties.setSecret("test-secret-header");
        properties.setSender("SmartRobor");
        sender = new PlasGateSmsOtpSender(builder.build(), properties, new ObjectMapper());
    }

    @Test
    void acceptsProvisionalStructuredGatewayJsonFormatsAndSendsUtf8EnKmPayloads() {
        // Provisional mocked compatibility pending live PlasGate UAT confirmation:
        // tracking IDs and message_count are metadata only and never establish acceptance alone.
        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("X-Secret", "test-secret-header"))
                .andExpect(content().contentTypeCompatibleWith(JSON_UTF8))
                .andExpect(jsonPath("$.sender").value("SmartRobor"))
                .andExpect(jsonPath("$.to").value("85512345678"))
                .andExpect(jsonPath("$.content").value("SmartRobor: Your verification code is 654321. Expires in 3 min."))
                .andRespond(withSuccess("{\"status\":\"queued\",\"queue_id\":\"q-12345\",\"message_count\":1}", MediaType.APPLICATION_JSON));

        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("X-Secret", "test-secret-header"))
                .andExpect(content().contentTypeCompatibleWith(JSON_UTF8))
                .andExpect(jsonPath("$.to").value("855961234567"))
                .andExpect(jsonPath("$.content").value("SmartRobor: លេខកូដកំណត់ពាក្យសម្ងាត់ថ្មីគឺ 112233 (ផុតកំណត់ក្នុង 3 នាទី)។"))
                .andRespond(withSuccess("{\"success\":true,\"data\":{\"message_id\":\"msg-987\",\"message_count\":1}}", MediaType.APPLICATION_JSON));

        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andRespond(withSuccess("{\"status\":\"queued\"}", MediaType.APPLICATION_JSON));
        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andRespond(withSuccess("{\"success\":true}", MediaType.APPLICATION_JSON));
        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andRespond(withSuccess("{\"status\":\"accepted\",\"queue_id\":\"q-99\",\"code\":200}", MediaType.APPLICATION_JSON));
        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andRespond(withSuccess("{\"success\":true,\"code\":\"200\",\"data\":{\"queue_id\":\"q-200\",\"status\":\"queued\"}}", MediaType.APPLICATION_JSON));
        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andRespond(withSuccess("{\"success\":true,\"message_id\":123456,\"code\":0}", MediaType.APPLICATION_JSON));
        mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                .andRespond(withSuccess("{\"data\":{\"status\":\"sent\",\"batch_id\":\"batch-42\"}}", MediaType.APPLICATION_JSON));

        sender.sendRegistrationOtp("012 345 678", "Sokha", "654321", "en", 180);
        sender.sendPasswordResetOtp("+855 96 123 4567", "Sokha", "112233", "km", 180);
        sender.sendRegistrationOtp("012345678", "Sokha", "222333", "km", 180);
        sender.sendRegistrationOtp("012345678", "Sokha", "333444", "en", 180);
        sender.sendPasswordResetOtp("012345678", "Sokha", "444555", "en", 180);
        sender.sendRegistrationOtp("012345678", "Sokha", "555666", "en", 180);
        sender.sendPasswordResetOtp("012345678", "Sokha", "666777", "km", 180);
        sender.sendRegistrationOtp("012345678", "Sokha", "777888", "en", 180);

        mockServer.verify();
    }

    @Test
    void rejectsTrackingMetadataOnlyAndInvalidMessageCountForBothRegistrationAndPasswordReset() {
        List<String> rejectedPayloads = List.of(
                "{\"queue_id\":\"q1\"}",
                "{\"message_id\":\"msg-123\"}",
                "{\"data\":{\"message_id\":\"msg-123\"}}",
                "{\"queue_id\":\"q-12345\",\"message_count\":1}",
                "{\"message_id\":123456,\"code\":0}",
                "{\"queue_id\":\"q1\",\"message_count\":0}",
                "{\"queue_id\":\"q1\",\"message_count\":-1}",
                "{\"success\":true,\"message_count\":0}",
                "{\"status\":\"queued\",\"message_count\":0}",
                "{\"success\":true,\"message_count\":-2}",
                "{\"success\":true,\"message_count\":null}",
                "{\"success\":true,\"message_count\":\"\"}",
                "{\"success\":true,\"message_count\":\"0\"}",
                "{\"success\":true,\"message_count\":\"1\"}",
                "{\"success\":true,\"message_count\":\"abc\"}",
                "{\"success\":true,\"message_count\":1.5}",
                "{\"success\":true,\"message_count\":true}",
                "{\"success\":true,\"data\":{\"message_count\":0}}",
                "{\"status\":\"queued\",\"data\":{\"messageCount\":0}}"
        );

        // Expect exactly one outbound HTTP call per probe (no automatic retries).
        for (int i = 0; i < rejectedPayloads.size(); i++) {
            String body = rejectedPayloads.get(i);
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
        }

        for (String body : rejectedPayloads) {
            assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected registration SMS rejection for tracking/message_count payload: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
            assertThatThrownBy(() -> sender.sendPasswordResetOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected password reset SMS rejection for tracking/message_count payload: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
        }

        mockServer.verify();
    }

    @Test
    void rejectsDuplicateJsonKeysForBothRegistrationAndPasswordReset() {
        // Raw JSON literals keep duplicate and escaped-equivalent keys intact until Jackson parses them.
        List<String> duplicateKeyPayloads = List.of(
                "{\"success\":false,\"success\":true}",
                "{\"success\":true,\"success\":false}",
                "{\"success\":true,\"success\":true}",
                "{\"status\":\"failed\",\"status\":\"queued\"}",
                "{\"status\":\"queued\",\"status\":\"failed\"}",
                "{\"error\":\"denied\",\"error\":null,\"success\":true}",
                "{\"code\":401,\"code\":200,\"success\":true}",
                "{\"queue_id\":\"0\",\"queue_id\":\"q1\",\"success\":true}",
                "{\"data\":{\"success\":false,\"success\":true}}",
                "{\"data\":{\"status\":\"failed\",\"status\":\"accepted\"}}",
                "{\"data\":{\"error\":\"denied\",\"error\":null},\"success\":true}",
                "{\"\\u0073uccess\":false,\"success\":true}",
                "{\"data\":{\"st\\u0061tus\":\"failed\",\"status\":\"queued\"}}",
                "{\"success\":true,\"meta\":{\"nested\":{\"a\":1,\"a\":2}}}",
                "{\"success\":true,\"items\":[{\"k\":\"1\",\"k\":\"2\"}]}"
        );

        for (int i = 0; i < duplicateKeyPayloads.size(); i++) {
            String body = duplicateKeyPayloads.get(i);
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
        }

        for (String body : duplicateKeyPayloads) {
            assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected registration SMS rejection for duplicate-key JSON: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
            assertThatThrownBy(() -> sender.sendPasswordResetOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected password reset SMS rejection for duplicate-key JSON: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
        }

        mockServer.verify();
    }

    @Test
    void rejectsAllFiveCodexAmbiguousAndContradictoryPayloadsForBothRegistrationAndPasswordReset() {
        List<String> codexProbes = List.of(
                "{\"queue_id\":\"q1\",\"status\":\"cancelled\"}",
                "{\"success\":true,\"code\":\"401\"}",
                "{\"data\":\"Success false\"}",
                "{\"message_id\":\"0\",\"status\":\"undeliverable\"}",
                "{\"queue_id\":\"q1\",\"success\":\"0\"}"
        );

        // Expect exactly one outbound HTTP call per probe (no automatic retries).
        for (String body : codexProbes) {
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
        }

        for (String body : codexProbes) {
            assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected registration SMS rejection for Codex probe: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
            assertThatThrownBy(() -> sender.sendPasswordResetOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected password reset SMS rejection for Codex probe: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
        }

        mockServer.verify();
    }

    @Test
    void rejectsOversizedNumericControlFieldsWithServiceUnavailableOnBothPaths() {
        List<String> oversizedPayloads = List.of(
                "{\"success\":true,\"code\":18446744073709551616}",
                "{\"success\":true,\"code\":-18446744073709551616}",
                "{\"success\":true,\"code\":\"18446744073709551616\"}",
                "{\"success\":true,\"error_code\":18446744073709551616}",
                "{\"success\":true,\"status\":18446744073709551616}",
                "{\"success\":18446744073709551616}",
                "{\"success\":true,\"error\":18446744073709551616}",
                "{\"success\":true,\"error\":1e400}",
                "{\"success\":true,\"message_count\":-18446744073709551616}",
                "{\"success\":true,\"message_count\":1e400}"
        );

        for (int i = 0; i < oversizedPayloads.size(); i++) {
            String body = oversizedPayloads.get(i);
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
        }

        for (String body : oversizedPayloads) {
            assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected controlled ServiceUnavailableException on registration for oversized numeric body: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
            assertThatThrownBy(() -> sender.sendPasswordResetOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected controlled ServiceUnavailableException on reset for oversized numeric body: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
        }

        mockServer.verify();
    }

    @Test
    void rejectsEmptyHtmlPlainTextMalformedUnknownErrorPlaceholderAndContradictoryHttp200ResponsesWithoutRetry() {
        List<String> rejectedBodies = List.of(
                "",
                "   \r\n  ",
                "<html><body>Maintenance</body></html>",
                "OK",
                "{broken",
                "{\"success\":true}<html>trailing</html>",
                "{}",
                "[]",
                "\"ok\"",
                "{\"notice\":\"maintenance\",\"id\":\"trace-1\"}",
                "{\"data\":\"Success \\\"c723d42a-c3ee-452c-940b-3d8e8b944868\\\"\"}",
                "{\"queue_id\":\"0\"}",
                "{\"queue_id\":0}",
                "{\"queue_id\":-1}",
                "{\"queue_id\":true}",
                "{\"queue_id\":\"\"}",
                "{\"queue_id\":\"null\"}",
                "{\"message_id\":[]}",
                "{\"message_id\":{}}",
                "{\"message_id\":null,\"success\":true}",
                "{\"queue_id\":\"0\",\"status\":\"queued\"}",
                "{\"queue_id\":\"q1\",\"error\":\"denied\"}",
                "{\"queue_id\":\"q1\",\"errors\":[\"bad sender\"]}",
                "{\"queue_id\":\"q1\",\"error_code\":\"401\"}",
                "{\"data\":{\"message_id\":\"msg-1\"},\"error\":\"blocked\"}",
                "{\"success\":false}",
                "{\"error\":\"insufficient_balance\"}",
                "{\"status\":\"error\",\"message\":\"Invalid sender\"}",
                "{\"code\":401,\"message\":\"Unauthorized\"}",
                "{\"data\":\"Error \\\"invalid destination\\\"\"}",
                "{\"status\":\"queued\",\"error\":\"invalid sender\"}",
                "{\"success\":true,\"status\":\"failed\"}",
                "{\"queue_id\":\"q-1\",\"success\":false}",
                "{\"queue_id\":\"q-1\",\"success\":0}",
                "{\"queue_id\":\"q-1\",\"success\":\"false\"}",
                "{\"success\":true,\"data\":{\"status\":\"cancelled\"}}",
                "{\"status\":\"queued\",\"data\":{\"code\":\"500\"}}",
                "{\"queue_id\":\"q1\",\"code\":\"ERR_AUTH\"}",
                "{\"queue_id\":\"q1\",\"code\":500}",
                "{\"queue_id\":\"q1\",\"code\":-1}",
                "{\"queue_id\":\"q1\",\"status\":\"pending\"}",
                "{\"success\":true,\"status\":\"processing\"}",
                "{\"queue_id\":\"q1\",\"status\":123}",
                "{\"success\":\"true\"}",
                "{\"success\":1}"
        );

        for (String body : rejectedBodies) {
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
        }

        for (String body : rejectedBodies) {
            assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .as("Expected rejection for HTTP 200 body: %s", body)
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
        }

        mockServer.verify();
    }

    @Test
    void rejectsHttp4xxAnd5xxResponsesWithControlledCategories() {
        List<HttpStatus> statuses = List.of(
                HttpStatus.BAD_REQUEST,
                HttpStatus.UNAUTHORIZED,
                HttpStatus.FORBIDDEN,
                HttpStatus.TOO_MANY_REQUESTS,
                HttpStatus.INTERNAL_SERVER_ERROR,
                HttpStatus.SERVICE_UNAVAILABLE
        );
        for (HttpStatus status : statuses) {
            mockServer.expect(requestTo(SEND_URL))
                    .andRespond(withStatus(status));
        }

        for (HttpStatus status : statuses) {
            assertThatThrownBy(() -> sender.sendPasswordResetOtp("85512345678", "Sokha", "123456", "en", 180))
                    .as("Expected rejection for HTTP %s", status.value())
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessage("Unable to send verification SMS right now. Please try again.");
        }

        mockServer.verify();
    }

    @Test
    void rejectsTimeoutsAndConnectionErrorsAndLogsCategoriesOnly() {
        Logger logger = (Logger) LoggerFactory.getLogger(PlasGateSmsOtpSender.class);
        ListAppender<ILoggingEvent> appender = new ListAppender<>();
        appender.start();
        logger.addAppender(appender);
        try {
            PlasGateSmsOtpSender timeoutSender = new PlasGateSmsOtpSender(
                    RestClient.builder().requestFactory(failingFactory(new SocketTimeoutException("read timed out"))).build(),
                    properties,
                    new ObjectMapper()
            );
            assertThatThrownBy(() -> timeoutSender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .isInstanceOf(ServiceUnavailableException.class);

            PlasGateSmsOtpSender connectSender = new PlasGateSmsOtpSender(
                    RestClient.builder().requestFactory(failingFactory(new ConnectException("connection refused"))).build(),
                    properties,
                    new ObjectMapper()
            );
            assertThatThrownBy(() -> connectSender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .isInstanceOf(ServiceUnavailableException.class);

            assertThat(appender.list).extracting(ILoggingEvent::getFormattedMessage)
                    .anyMatch(m -> m.contains("NETWORK_TIMEOUT") && m.contains("855****5678"))
                    .anyMatch(m -> m.contains("NETWORK_CONNECTION_ERROR") && m.contains("855****5678"));
        } finally {
            logger.detachAppender(appender);
        }
    }

    @Test
    void neverLeaksOtpPhoneOrCredentialsFromEchoedProviderErrors() {
        Logger logger = (Logger) LoggerFactory.getLogger(PlasGateSmsOtpSender.class);
        ListAppender<ILoggingEvent> appender = new ListAppender<>();
        appender.start();
        logger.addAppender(appender);
        try {
            String echoedError = "{\"error\":\"bad otp 654321 for 85512345678 key=test-private-key sec=test-secret-header\"}";
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withStatus(HttpStatus.BAD_REQUEST)
                            .contentType(MediaType.APPLICATION_JSON)
                            .body(echoedError));
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(echoedError, MediaType.APPLICATION_JSON));
            String duplicateKeyLeak = "{\"success\":false,\"success\":true,\"654321_85512345678\":\"test-private-key\",\"654321_85512345678\":\"test-secret-header\"}";
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess("{\"queue_id\":\"q1\",\"status\":\"cancelled\",\"detail\":\"654321 85512345678 test-private-key test-secret-header\"}", MediaType.APPLICATION_JSON));
            mockServer.expect(ExpectedCount.once(), requestTo(SEND_URL))
                    .andRespond(withSuccess(duplicateKeyLeak, MediaType.APPLICATION_JSON));

            assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .isInstanceOf(ServiceUnavailableException.class)
                    .satisfies(ex -> assertThat(ex.getMessage())
                            .doesNotContain("654321", "85512345678", "test-private-key", "test-secret-header"));

            assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "654321", "en", 180))
                    .isInstanceOf(ServiceUnavailableException.class)
                    .satisfies(ex -> assertThat(ex.getMessage())
                            .doesNotContain("654321", "85512345678", "test-private-key", "test-secret-header"));

            assertThatThrownBy(() -> sender.sendPasswordResetOtp("85512345678", "Sokha", "654321", "en", 180))
                    .isInstanceOf(ServiceUnavailableException.class)
                    .satisfies(ex -> assertThat(ex.getMessage())
                            .doesNotContain("654321", "85512345678", "test-private-key", "test-secret-header"));

            assertThatThrownBy(() -> sender.sendPasswordResetOtp("85512345678", "Sokha", "654321", "en", 180))
                    .isInstanceOf(ServiceUnavailableException.class)
                    .satisfies(ex -> assertThat(ex.getMessage())
                            .doesNotContain("654321", "85512345678", "test-private-key", "test-secret-header"));

            mockServer.verify();
            List<String> messages = appender.list.stream().map(ILoggingEvent::getFormattedMessage).toList();
            assertThat(messages)
                    .anyMatch(m -> m.contains("HTTP_BAD_REQUEST") && m.contains("855****5678"))
                    .anyMatch(m -> m.contains("GATEWAY_ERROR_PAYLOAD") && m.contains("855****5678"))
                    .anyMatch(m -> m.contains("INVALID_JSON_RESPONSE") && m.contains("855****5678"))
                    .noneMatch(m -> m.contains("654321")
                            || m.contains("85512345678")
                            || m.contains("test-private-key")
                            || m.contains("test-secret-header"));
        } finally {
            logger.detachAppender(appender);
        }
    }

    @Test
    void failsFastWhenCredentialsMissing() {
        properties.setPrivateKey("");
        assertThatThrownBy(() -> sender.sendRegistrationOtp("85512345678", "Sokha", "123456", "en", 180))
                .isInstanceOf(ServiceUnavailableException.class);
        mockServer.verify();
    }

    private ClientHttpRequestFactory failingFactory(IOException failure) {
        return (URI uri, HttpMethod httpMethod) -> new org.springframework.mock.http.client.MockClientHttpRequest(httpMethod, uri) {
            @Override
            protected org.springframework.http.client.ClientHttpResponse executeInternal() throws IOException {
                throw failure;
            }
        };
    }
}
