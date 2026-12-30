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

@Entity
@Table(name = "ai_user_feedback", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class AiUserFeedback {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "user_id", nullable = false, updatable = false)
    private UUID userId;

    @Column(name = "target_type", nullable = false, length = 30)
    private String targetType;

    @Column(name = "target_id", nullable = false)
    private UUID targetId;

    @Column(name = "rating")
    private Integer rating;

    @Column(name = "helpful")
    private Boolean helpful;

    @Column(name = "comment", columnDefinition = "text")
    private String comment;

    @Column(name = "ai_version", length = 40)
    private String aiVersion;

    @Column(name = "feedback_scope", nullable = false, length = 30)
    private String feedbackScope = "APP_USER_FEEDBACK";

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @PrePersist
    void prePersist() {
        if (this.createdAt == null) {
            this.createdAt = Instant.now();
        }
        if (this.feedbackScope == null || this.feedbackScope.isBlank()) {
            this.feedbackScope = "APP_USER_FEEDBACK";
        }
    }
}
