package com.smartrobor.backend.ai.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;
import tools.jackson.databind.JsonNode;

@Entity
@Table(name = "ai_risk_assessments", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class AiRiskAssessment {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "user_id", nullable = false, updatable = false)
    private UUID userId;

    @Column(name = "project_id")
    private UUID projectId;

    @Column(name = "business_id", nullable = false, length = 80)
    private String businessId;

    @Column(name = "province", length = 100)
    private String province;

    @Column(name = "business_risk_level", nullable = false, length = 30)
    private String businessRiskLevel;

    @Column(name = "data_uncertainty_level", nullable = false, length = 30)
    private String dataUncertaintyLevel;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "request_payload_json", nullable = false, columnDefinition = "jsonb")
    private JsonNode requestPayloadJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "response_payload_json", nullable = false, columnDefinition = "jsonb")
    private JsonNode responsePayloadJson;

    @Column(name = "ai_version", nullable = false, length = 40)
    private String aiVersion;

    @Column(name = "ai_engine", nullable = false, length = 80)
    private String aiEngine;

    @Column(name = "profitability_prediction_enabled", nullable = false)
    private Boolean profitabilityPredictionEnabled = Boolean.FALSE;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @PrePersist
    void prePersist() {
        if (this.createdAt == null) {
            this.createdAt = Instant.now();
        }
        if (this.profitabilityPredictionEnabled == null) {
            this.profitabilityPredictionEnabled = Boolean.FALSE;
        }
    }
}
