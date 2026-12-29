package com.smartrobor.backend.planning.idea.model;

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
@Table(name = "ai_business_ideas", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class AiBusinessIdea {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    // Permanently binds each generated idea to a single parent project for strict project isolation.
    @Column(name = "project_id", nullable = false, updatable = false)
    private UUID projectId;

    @Column(name = "title", nullable = false, length = 200)
    private String title;

    @Column(name = "summary", nullable = false, columnDefinition = "text")
    private String summary;

    // Mapped with SqlTypes.JSON + jsonb columnDefinition so Hibernate ddl-auto=validate matches PostgreSQL jsonb.
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "assumptions_json", columnDefinition = "jsonb")
    private JsonNode assumptionsJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "risks_json", columnDefinition = "jsonb")
    private JsonNode risksJson;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "validation_checklist_json", columnDefinition = "jsonb")
    private JsonNode validationChecklistJson;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @PrePersist
    void prePersist() {
        if (this.createdAt == null) {
            this.createdAt = Instant.now();
        }
    }
}
