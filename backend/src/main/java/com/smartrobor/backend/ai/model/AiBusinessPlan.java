package com.smartrobor.backend.ai.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.PreUpdate;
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
@Table(name = "ai_business_plans", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class AiBusinessPlan {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "user_id", nullable = false, updatable = false)
    private UUID userId;

    @Column(name = "project_id")
    private UUID projectId;

    @Column(name = "request_key")
    private UUID requestKey;

    @Column(name = "title", nullable = false, length = 200)
    private String title;

    @Column(name = "business_name", nullable = false, length = 180)
    private String businessName;

    @Column(name = "business_category", nullable = false, length = 80)
    private String businessCategory;

    @Column(name = "province", nullable = false, length = 100)
    private String province;

    @Column(name = "language", nullable = false, length = 5)
    private String language = "en";

    @Column(name = "version_no", nullable = false)
    private Integer versionNo = 1;

    @Column(name = "fastapi_v7_project_id", length = 80)
    private String fastapiV7ProjectId;

    @Column(name = "fastapi_v7_token", length = 128)
    private String fastapiV7Token;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "plan_json", nullable = false, columnDefinition = "jsonb")
    private JsonNode planJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "swot_json", columnDefinition = "jsonb")
    private JsonNode swotJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "canvas_json", columnDefinition = "jsonb")
    private JsonNode canvasJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "financial_json", columnDefinition = "jsonb")
    private JsonNode financialJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "market_json", columnDefinition = "jsonb")
    private JsonNode marketJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "roadmap_json", columnDefinition = "jsonb")
    private JsonNode roadmapJson;

    @Column(name = "ai_version", nullable = false, length = 40)
    private String aiVersion;

    @Column(name = "ai_engine", nullable = false, length = 80)
    private String aiEngine;

    @Column(name = "profitability_prediction_enabled", nullable = false)
    private Boolean profitabilityPredictionEnabled = Boolean.FALSE;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    @PrePersist
    void prePersist() {
        Instant now = Instant.now();
        if (this.createdAt == null) {
            this.createdAt = now;
        }
        this.updatedAt = now;
        if (this.versionNo == null) {
            this.versionNo = 1;
        }
        if (this.profitabilityPredictionEnabled == null) {
            this.profitabilityPredictionEnabled = Boolean.FALSE;
        }
    }

    @PreUpdate
    void preUpdate() {
        this.updatedAt = Instant.now();
    }
}
