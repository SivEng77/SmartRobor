package com.smartrobor.backend.ai.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;
import tools.jackson.databind.JsonNode;

@Entity
@Table(name = "ai_financial_simulations", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class AiFinancialSimulation {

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

    @Column(name = "simulation_type", nullable = false, length = 20)
    private String simulationType;

    @Column(name = "business_id", nullable = false, length = 80)
    private String businessId;

    @Column(name = "what_if_type", length = 40)
    private String whatIfType;

    @Column(name = "investment_budget", nullable = false, precision = 14, scale = 2)
    private BigDecimal investmentBudget;

    @Column(name = "emergency_reserve", nullable = false, precision = 14, scale = 2)
    private BigDecimal emergencyReserve = BigDecimal.ZERO;

    @Column(name = "currency", nullable = false, length = 3)
    private String currency = "USD";

    @Column(name = "premises", nullable = false, length = 20)
    private String premises = "rent";

    @Column(name = "is_simulated_estimate", nullable = false)
    private Boolean simulatedEstimate = Boolean.TRUE;

    @Column(name = "startup_cost_base", precision = 14, scale = 2)
    private BigDecimal startupCostBase;

    @Column(name = "monthly_fixed_cost_base", precision = 14, scale = 2)
    private BigDecimal monthlyFixedCostBase;

    @Column(name = "break_even_revenue", precision = 14, scale = 2)
    private BigDecimal breakEvenRevenue;

    @Column(name = "break_even_units", precision = 14, scale = 2)
    private BigDecimal breakEvenUnits;

    @Column(name = "funding_gap_base", precision = 14, scale = 2)
    private BigDecimal fundingGapBase;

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

    @Column(name = "disclaimer", nullable = false, columnDefinition = "text")
    private String disclaimer;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @PrePersist
    void prePersist() {
        if (this.createdAt == null) {
            this.createdAt = Instant.now();
        }
        if (this.simulatedEstimate == null) {
            this.simulatedEstimate = Boolean.TRUE;
        }
    }
}
