package com.smartrobor.backend.planning.project.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Entity
@Table(name = "business_projects", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class BusinessProject {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "entrepreneur_id", nullable = false, updatable = false)
    private UUID entrepreneurId;

    // Nullable when skipped by EXISTING businesses or before a NEW owner selects an idea (SP1-05).
    @Column(name = "selected_idea_id", unique = true)
    private UUID selectedIdeaId;

    @Column(name = "title", nullable = false, length = 200)
    private String title;

    @Column(name = "budget_amount", precision = 14, scale = 2)
    private BigDecimal budgetAmount;

    // SmartRobor standardizes financial planning and monitoring in USD (chk_business_projects_currency).
    @Column(name = "currency", nullable = false, length = 3)
    private String currency = "USD";

    @Column(name = "province", nullable = false, length = 100)
    private String province;

    // Note: location_point (PostGIS geography(Point, 4326)) is read/updated via native PostGIS queries
    // in BusinessProjectRepository so Hibernate ddl-auto=validate stays compatible without spatial dialect issues.

    @Column(name = "skills", columnDefinition = "text")
    private String skills;

    @Column(name = "goals", columnDefinition = "text")
    private String goals;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false, length = 20)
    private ProjectStatus status = ProjectStatus.DRAFT;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @Enumerated(EnumType.STRING)
    @Column(name = "entry_mode", nullable = false, updatable = false, length = 10)
    private EntryMode entryMode;

    @Column(name = "opened_on")
    private LocalDate openedOn;

    @PrePersist
    void prePersist() {
        if (this.currency == null || this.currency.isBlank()) {
            this.currency = "USD";
        }
        if (this.status == null) {
            this.status = this.entryMode == EntryMode.EXISTING ? ProjectStatus.OPERATING : ProjectStatus.DRAFT;
        }
        if (this.createdAt == null) {
            this.createdAt = Instant.now();
        }
    }
}
