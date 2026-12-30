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
@Table(name = "ai_chat_messages", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class AiChatMessage {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "conversation_id", nullable = false, updatable = false)
    private UUID conversationId;

    @Column(name = "user_id", nullable = false, updatable = false)
    private UUID userId;

    @Column(name = "request_key")
    private UUID requestKey;

    @Column(name = "role", nullable = false, length = 15)
    private String role;

    @Column(name = "content", nullable = false, columnDefinition = "text")
    private String content;

    @Column(name = "language", nullable = false, length = 5)
    private String language = "km";

    @Column(name = "intent", length = 80)
    private String intent;

    @Column(name = "generation_mode", length = 40)
    private String generationMode;

    @Column(name = "ai_version", length = 40)
    private String aiVersion;

    @Column(name = "ai_engine", length = 80)
    private String aiEngine;

    @Column(name = "profitability_prediction_enabled", nullable = false)
    private Boolean profitabilityPredictionEnabled = Boolean.FALSE;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "metadata_json", columnDefinition = "jsonb")
    private JsonNode metadataJson;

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
