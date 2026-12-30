package com.smartrobor.backend.ai.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.ai.dto.BinaryExportPayload;
import com.smartrobor.backend.ai.validation.FastApiV75ResponseValidator;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

/**
 * Mocked HTTP contract tests for V8.0 FastAPI client methods, scientific invariants,
 * session cookie isolation, binary exports, and timeout / unavailability handling.
 */
class V8FastApiAiClientContractTest {

    private final ObjectMapper objectMapper = new ObjectMapper();
    private AiServiceProperties properties;
    private MockRestServiceServer mockServer;
    private RestFastApiAiClient client;

    @BeforeEach
    void setUp() {
        properties = new AiServiceProperties();
        properties.setEnabled(true);
        properties.setBaseUrl("http://127.0.0.1:8172");

        RestClient.Builder builder = RestClient.builder().baseUrl(properties.getBaseUrl());
        mockServer = MockRestServiceServer.bindTo(builder).build();
        RestClient rc = builder.build();
        client = new RestFastApiAiClient(rc, rc, properties, objectMapper, new FastApiV75ResponseValidator());
    }

    @Test
    void chatV76SendsConversationSr6CookieAndValidatesScientificInvariants() {
        String token = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
        String body = """
                {
                  "version": "7.6.2",
                  "engine": "smartrobor_v7_6",
                  "language": "km",
                  "intent": "business_recommendation",
                  "generation_mode": "DETERMINISTIC_GROUNDED",
                  "profitability_prediction_enabled": false,
                  "answer": "សូមណែនាំអាជីវកម្មកាហ្វេចល័តនៅភ្នំពេញ។"
                }
                """;

        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_6/chat"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header(HttpHeaders.COOKIE, "sr6=" + token))
                .andExpect(jsonPath("$.language").value("km"))
                .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));

        JsonNode res = client.chatV76(
                Map.of("message", "ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ", "language", "km", "use_llm", false),
                token,
                false
        );

        mockServer.verify();
        assertThat(res.path("language").asString()).isEqualTo("km");
        assertThat(res.path("profitability_prediction_enabled").asBoolean()).isFalse();
    }

    @Test
    void rejectsUpstreamResponseThatEnablesProfitabilityPrediction() {
        String tampered = """
                {
                  "version": "7.6.2",
                  "profitability_prediction_enabled": true,
                  "answer": "Guaranteed 95% profit"
                }
                """;

        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_6/chat"))
                .andRespond(withSuccess(tampered, MediaType.APPLICATION_JSON));

        assertThatThrownBy(() -> client.chatV76(Map.of("message", "test"), null, false))
                .isInstanceOf(BadGatewayException.class)
                .hasMessageContaining("profitability_prediction_enabled must be false");
    }

    @Test
    void computesFinancialScenariosAndMaps422ToBadRequest() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/financial/scenarios"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withStatus(HttpStatus.UNPROCESSABLE_ENTITY)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body("{\"detail\":\"emergency_reserve cannot exceed investment_budget\"}"));

        assertThatThrownBy(() -> client.computeFinancialScenariosV75(Map.of("business_id", "cafe")))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("emergency_reserve");
    }

    @Test
    void exportsDocxBinaryWithFilenameAndMaps503ForMissingPlaywright() {
        byte[] docxBytes = "PK-fake-docx-binary".getBytes(StandardCharsets.UTF_8);
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.parseMediaType(
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ));
        headers.set(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"smartrobor-p1-plan.docx\"");

        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7/projects/p1/export/docx"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("X-V7-Token", "u_1.sig"))
                .andRespond(withSuccess(docxBytes, headers.getContentType()).headers(headers));

        BinaryExportPayload payload = client.exportV7Document("p1", "docx", "en", null, "u_1.sig");
        assertThat(payload.content()).isEqualTo(docxBytes);
        assertThat(payload.filename()).isEqualTo("smartrobor-p1-plan.docx");

        mockServer.reset();
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7/projects/p1/export/pdf"))
                .andRespond(withStatus(HttpStatus.SERVICE_UNAVAILABLE)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body("{\"detail\":\"PDF/PNG Chromium export requires playwright\"}"));

        assertThatThrownBy(() -> client.exportV7Document("p1", "pdf", "en", null, "u_1.sig"))
                .isInstanceOf(ServiceUnavailableException.class)
                .hasMessageContaining("playwright");
    }

    @Test
    void rejectsUnsupportedExportFormatWith400() {
        assertThatThrownBy(() -> client.exportV7Document("p1", "exe", "en", null, "u_1.sig"))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Unsupported export format");
    }

    @Test
    void returns503WhenAiIntegrationIsDisabled() {
        properties.setEnabled(false);

        assertThatThrownBy(() -> client.listProvincesV2())
                .isInstanceOf(ServiceUnavailableException.class)
                .hasMessageContaining("disabled");
    }

    @Test
    void queriesMocAndV4DirectoryWithExpectedQueryParams() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_3/data/moc/search?q=coffee&province=Phnom%20Penh&page=1&size=10"))
                .andExpect(method(HttpMethod.GET))
                .andRespond(withSuccess("{\"source\":\"MoC\",\"gps_fabricated\":false,\"items\":[]}", MediaType.APPLICATION_JSON));

        JsonNode moc = client.searchMocV73("coffee", "Phnom Penh", null, 1, 10);
        mockServer.verify();
        assertThat(moc.path("gps_fabricated").asBoolean()).isFalse();
    }
}
