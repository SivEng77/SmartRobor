package com.smartrobor.backend.ai.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.PreUpdate;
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
@Table(name = "user_business_profiles", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class UserBusinessProfile {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "user_id", nullable = false, unique = true, updatable = false)
    private UUID userId;

    @Column(name = "province", length = 100)
    private String province;

    @Column(name = "latitude")
    private Double latitude;

    @Column(name = "longitude")
    private Double longitude;

    @Column(name = "preferred_language", nullable = false, length = 5)
    private String preferredLanguage = "km";

    @Column(name = "investment_budget", precision = 14, scale = 2)
    private BigDecimal investmentBudget;

    @Column(name = "emergency_reserve", precision = 14, scale = 2)
    private BigDecimal emergencyReserve;

    @Column(name = "currency", nullable = false, length = 3)
    private String currency = "USD";

    @Column(name = "premises", length = 20)
    private String premises;

    @Column(name = "work_commitment", length = 20)
    private String workCommitment;

    @Column(name = "available_hours_per_week")
    private Double availableHoursPerWeek;

    @Column(name = "risk_tolerance", length = 20)
    private String riskTolerance;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "skills_json", columnDefinition = "jsonb")
    private JsonNode skillsJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "goals_json", columnDefinition = "jsonb")
    private JsonNode goalsJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "business_modes_json", columnDefinition = "jsonb")
    private JsonNode businessModesJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "preferred_categories_json", columnDefinition = "jsonb")
    private JsonNode preferredCategoriesJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "excluded_categories_json", columnDefinition = "jsonb")
    private JsonNode excludedCategoriesJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "existing_equipment_json", columnDefinition = "jsonb")
    private JsonNode existingEquipmentJson;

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
        if (this.preferredLanguage == null || this.preferredLanguage.isBlank()) {
            this.preferredLanguage = "km";
        }
        if (this.currency == null || this.currency.isBlank()) {
            this.currency = "USD";
        }
    }

    @PreUpdate
    void preUpdate() {
        this.updatedAt = Instant.now();
    }
}
