package com.smartrobor.backend.ai.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.smartrobor.backend.ai.config.AiClientConfig;
import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.ai.dto.FastApiUserProfileV75;
import com.smartrobor.backend.ai.validation.FastApiV75ResponseValidator;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import com.smartrobor.backend.support.FastApiV75TestFixtures;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.http.HttpConnectTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.Executors;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

class RestFastApiAiClientTest {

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
        client = new RestFastApiAiClient(
                builder.build(),
                properties,
                objectMapper,
                new FastApiV75ResponseValidator()
        );
    }

    @Test
    void sendsStrictSnakeCaseProfileAndParsesValidV75RecommendResponse() {
        String validPayload = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "PARTIAL_RECOMMENDATIONS",
                3,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        ).toString();

        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(jsonPath("$.top_n").value(3))
                .andExpect(jsonPath("$.include_rag_evidence").value(false))
                .andExpect(jsonPath("$.topN").doesNotExist())
                .andExpect(jsonPath("$.profile.province").value("Phnom Penh"))
                .andExpect(jsonPath("$.profile.latitude").value(11.5564))
                .andExpect(jsonPath("$.profile.longitude").value(104.9282))
                .andExpect(jsonPath("$.profile.preferred_language").value("km"))
                .andExpect(jsonPath("$.profile.investment_budget").value(2500.0))
                .andExpect(jsonPath("$.profile.currency").value("USD"))
                .andExpect(jsonPath("$.profile.skills[0]").value("coffee"))
                .andExpect(jsonPath("$.profile.premises").doesNotExist())
                .andExpect(jsonPath("$.profile.emergency_reserve").doesNotExist())
                .andExpect(jsonPath("$.profile.preferredLanguage").doesNotExist())
                .andRespond(withSuccess(validPayload, MediaType.APPLICATION_JSON));

        FastApiRecommendRequest request = new FastApiRecommendRequest(
                new FastApiUserProfileV75(
                        "Phnom Penh", 11.5564, 104.9282, "km", 2500.0, null, "USD",
                        null, null, null, null, List.of("coffee"), null, null, null, null, null
                ),
                3,
                false
        );

        JsonNode result = client.recommendV75(request);

        mockServer.verify();
        assertThat(result.path("recommendation_status").asString()).isEqualTo("PARTIAL_RECOMMENDATIONS");
        assertThat(result.path("profitability_prediction_enabled").asBoolean()).isFalse();
        assertThat(result.path("disclaimer").asString()).isNotBlank();
        assertThat(result.path("recommendations").size()).isEqualTo(1);
    }

    @Test
    void acceptsValidEmptyResultResponseWithGuidanceAndDisclaimer() {
        String validEmpty = FastApiV75TestFixtures.recommendResponse(
                objectMapper, "NO_AFFORDABLE_BUSINESS", 3, List.of()
        ).toString();

        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withSuccess(validEmpty, MediaType.APPLICATION_JSON));

        JsonNode result = client.recommendV75(defaultRequest());

        mockServer.verify();
        assertThat(result.path("recommendation_status").asString()).isEqualTo("NO_AFFORDABLE_BUSINESS");
        assertThat(result.path("recommendations").isArray()).isTrue();
        assertThat(result.path("recommendations").size()).isZero();
    }

    @Test
    void rejectsEmptyObjectRootArrayMalformedAndContractViolatingPayloadsWith502() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withSuccess("{}", MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(BadGatewayException.class);

        mockServer.reset();
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withSuccess("[]", MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(BadGatewayException.class);

        mockServer.reset();
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withSuccess("null", MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(BadGatewayException.class);

        // R2: requested 3 but returned 1 as RECOMMENDATIONS_AVAILABLE -> 502.
        mockServer.reset();
        String badCardinality = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "RECOMMENDATIONS_AVAILABLE",
                3,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        ).toString();
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withSuccess(badCardinality, MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(BadGatewayException.class);

        mockServer.reset();
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withSuccess("""
                        {
                          "version": "7.5.1",
                          "engine": "7.5",
                          "recommendation_status": "RECOMMENDATIONS_AVAILABLE",
                          "profitability_prediction_enabled": true,
                          "disclaimer": "Disclaimer",
                          "recommendations": []
                        }
                        """, MediaType.APPLICATION_JSON));
        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(BadGatewayException.class)
                .hasMessageContaining("profitability_prediction_enabled");
    }

    @Test
    void mapsFastApi422ValidationErrorToBadRequestWithDetail() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withStatus(HttpStatus.UNPROCESSABLE_CONTENT)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body("{\"detail\": \"Unsupported province 'Atlantis'\"}"));

        FastApiRecommendRequest request = new FastApiRecommendRequest(
                new FastApiUserProfileV75(
                        "Atlantis", null, null, "en", 1000.0, null, "USD",
                        null, null, null, null, null, null, null, null, null, null
                ),
                3,
                false
        );

        assertThatThrownBy(() -> client.recommendV75(request))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Unsupported province 'Atlantis'");
    }

    @Test
    void mapsFastApi500ToBadGatewayAndNetworkErrorToServiceUnavailable() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withStatus(HttpStatus.INTERNAL_SERVER_ERROR));

        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(BadGatewayException.class)
                .hasMessageContaining("500");

        mockServer.reset();
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(req -> {
                    throw new IOException("Connection refused");
                });

        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(ServiceUnavailableException.class)
                .hasMessageContaining("unreachable");
    }

    @Test
    void returnsDisabledOrHealthStatusCleanly() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/health"))
                .andExpect(method(HttpMethod.GET))
                .andRespond(withSuccess("{\"status\":\"healthy\",\"engine\":\"ready\"}", MediaType.APPLICATION_JSON));

        AiHealthResponse up = client.checkHealth();
        assertThat(up.status()).isEqualTo("UP");
        assertThat(up.engine()).isEqualTo("ready");

        properties.setEnabled(false);
        AiHealthResponse disabled = client.checkHealth();
        assertThat(disabled.status()).isEqualTo("DISABLED");

        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(ServiceUnavailableException.class);
    }

    @Test
    void enforcesRealHttpTimeoutsMalformedBodyAndBaseUrlNormalizationViaAiClientConfig() throws Exception {
        String validPayload = FastApiV75TestFixtures.recommendResponse(
                objectMapper,
                "PARTIAL_RECOMMENDATIONS",
                3,
                List.of(FastApiV75TestFixtures.coffeeRecommendation(objectMapper))
        ).toString();

        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.setExecutor(Executors.newCachedThreadPool());
        try {
            server.createContext("/health", exchange -> {
                byte[] body = "{\"status\":\"healthy\",\"engine\":\"ready\"}".getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(200, body.length);
                exchange.getResponseBody().write(body);
                exchange.close();
            });
            server.createContext("/api/v7_5/recommend", exchange -> {
                byte[] body = validPayload.getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(200, body.length);
                exchange.getResponseBody().write(body);
                exchange.close();
            });
            server.start();

            // Verify trailing slash normalization and real HTTP round-trip on an arbitrary configured port.
            AiServiceProperties realProps = new AiServiceProperties();
            realProps.setEnabled(true);
            realProps.setBaseUrl("http://127.0.0.1:" + server.getAddress().getPort() + "/");
            realProps.setConnectTimeoutMs(500);
            realProps.setReadTimeoutMs(1000);

            RestFastApiAiClient realClient = new RestFastApiAiClient(
                    new AiClientConfig().aiServiceRestClient(realProps),
                    realProps,
                    objectMapper,
                    new FastApiV75ResponseValidator()
            );

            assertThat(realClient.checkHealth().status()).isEqualTo("UP");
            assertThat(realClient.recommendV75(defaultRequest()).path("recommendations").size()).isEqualTo(1);
        } finally {
            server.stop(0);
        }

        // Verify real read timeout maps to 503 ServiceUnavailableException.
        HttpServer slowServer = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        slowServer.setExecutor(Executors.newCachedThreadPool());
        try {
            slowServer.createContext("/api/v7_5/recommend", exchange -> {
                try {
                    Thread.sleep(2200);
                } catch (InterruptedException ignored) {
                    Thread.currentThread().interrupt();
                }
                byte[] body = "{}".getBytes(StandardCharsets.UTF_8);
                exchange.sendResponseHeaders(200, body.length);
                exchange.getResponseBody().write(body);
                exchange.close();
            });
            slowServer.start();

            AiServiceProperties timeoutProps = new AiServiceProperties();
            timeoutProps.setEnabled(true);
            timeoutProps.setBaseUrl("http://127.0.0.1:" + slowServer.getAddress().getPort());
            timeoutProps.setConnectTimeoutMs(500);
            timeoutProps.setReadTimeoutMs(1000);

            RestFastApiAiClient timeoutClient = new RestFastApiAiClient(
                    new AiClientConfig().aiServiceRestClient(timeoutProps),
                    timeoutProps,
                    objectMapper,
                    new FastApiV75ResponseValidator()
            );

            assertThatThrownBy(() -> timeoutClient.recommendV75(defaultRequest()))
                    .isInstanceOf(ServiceUnavailableException.class)
                    .hasMessageContaining("timed out");
        } finally {
            slowServer.stop(0);
        }

        // Verify malformed non-JSON HTTP 200 payload maps to 502 BadGatewayException.
        HttpServer brokenServer = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        brokenServer.setExecutor(Executors.newCachedThreadPool());
        try {
            brokenServer.createContext("/api/v7_5/recommend", exchange -> {
                byte[] body = "<html>not-json</html>".getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(200, body.length);
                exchange.getResponseBody().write(body);
                exchange.close();
            });
            brokenServer.start();

            AiServiceProperties brokenProps = new AiServiceProperties();
            brokenProps.setEnabled(true);
            brokenProps.setBaseUrl("http://127.0.0.1:" + brokenServer.getAddress().getPort());
            brokenProps.setConnectTimeoutMs(500);
            brokenProps.setReadTimeoutMs(1000);

            RestFastApiAiClient brokenClient = new RestFastApiAiClient(
                    new AiClientConfig().aiServiceRestClient(brokenProps),
                    brokenProps,
                    objectMapper,
                    new FastApiV75ResponseValidator()
            );

            assertThatThrownBy(() -> brokenClient.recommendV75(defaultRequest()))
                    .isInstanceOf(BadGatewayException.class);
        } finally {
            brokenServer.stop(0);
        }

        // Verify real closed loopback port maps to 503 and health reports DOWN.
        int closedPort;
        try (ServerSocket socket = new ServerSocket(0)) {
            closedPort = socket.getLocalPort();
        }
        AiServiceProperties unreachableProps = new AiServiceProperties();
        unreachableProps.setEnabled(true);
        unreachableProps.setBaseUrl("http://127.0.0.1:" + closedPort);
        unreachableProps.setConnectTimeoutMs(500);
        unreachableProps.setReadTimeoutMs(1000);

        RestFastApiAiClient unreachableClient = new RestFastApiAiClient(
                new AiClientConfig().aiServiceRestClient(unreachableProps),
                unreachableProps,
                objectMapper,
                new FastApiV75ResponseValidator()
        );
        assertThat(unreachableClient.checkHealth().status()).isEqualTo("DOWN");
        assertThatThrownBy(() -> unreachableClient.recommendV75(defaultRequest()))
                .isInstanceOf(ServiceUnavailableException.class);
    }

    @Test
    void mapsConnectTimeoutAndHttp400ValidationErrorsCleanly() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(req -> {
                    throw new HttpConnectTimeoutException("HTTP connect timed out");
                });
        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(ServiceUnavailableException.class)
                .hasMessageContaining("timed out");

        mockServer.reset();
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withStatus(HttpStatus.BAD_REQUEST)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body("{\"detail\": [{\"msg\": \"Input should be a valid number\"}]}"));
        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Input should be a valid number");
    }

    @Test
    void rejectsNonRfc1123UnderscoreHostnamesInAiClientConfig() {
        AiServiceProperties invalidProps = new AiServiceProperties();
        invalidProps.setBaseUrl("http://ai_service:8172");

        assertThatThrownBy(() -> new AiClientConfig().aiServiceRestClient(invalidProps))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("RFC-1123");

        AiServiceProperties validDockerDnsProps = new AiServiceProperties();
        validDockerDnsProps.setBaseUrl("http://ai-service:8172");
        assertThat(new AiClientConfig().aiServiceRestClient(validDockerDnsProps)).isNotNull();
    }

    @Test
    void mapsUpstream503MissingDatasetsToServiceUnavailableAndSurfacesDegradedHealthMessage() {
        mockServer.expect(requestTo("http://127.0.0.1:8172/api/v7_5/recommend"))
                .andRespond(withStatus(HttpStatus.SERVICE_UNAVAILABLE)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body("{\"detail\": \"Required runtime datasets are not provisioned\"}"));

        assertThatThrownBy(() -> client.recommendV75(defaultRequest()))
                .isInstanceOf(ServiceUnavailableException.class)
                .hasMessageContaining("Required runtime datasets are not provisioned");

        mockServer.reset();
        mockServer.expect(requestTo("http://127.0.0.1:8172/health"))
                .andRespond(withSuccess(
                        "{\"status\":\"degraded\",\"engine\":\"datasets_missing\",\"ready\":false,"
                                + "\"message\":\"FastAPI process is alive, but required external AI runtime datasets are not provisioned.\"}",
                        MediaType.APPLICATION_JSON
                ));

        AiHealthResponse degraded = client.checkHealth();
        assertThat(degraded.status()).isEqualTo("DEGRADED");
        assertThat(degraded.engine()).isEqualTo("datasets_missing");
        assertThat(degraded.message()).contains("datasets are not provisioned");
    }

    private FastApiRecommendRequest defaultRequest() {
        return new FastApiRecommendRequest(
                new FastApiUserProfileV75(
                        "Phnom Penh", null, null, "km", 1000.0, null, "USD",
                        null, null, null, null, null, null, null, null, null, null
                ),
                3,
                false
        );
    }
}
