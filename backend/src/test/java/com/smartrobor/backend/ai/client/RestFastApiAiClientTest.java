package com.smartrobor.backend.ai.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.smartrobor.backend.ai.config.AiServiceProperties;
import com.smartrobor.backend.ai.dto.AiHealthResponse;
import com.smartrobor.backend.ai.dto.FastApiRecommendRequest;
import com.smartrobor.backend.ai.dto.FastApiUserProfileV75;
import com.smartrobor.backend.ai.validation.FastApiV75ResponseValidator;
import com.smartrobor.backend.common.exception.BadGatewayException;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import com.smartrobor.backend.support.FastApiV75TestFixtures;
import java.io.IOException;
import java.util.List;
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
