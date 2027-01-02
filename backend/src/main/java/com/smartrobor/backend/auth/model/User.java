package com.smartrobor.backend.auth.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import jakarta.persistence.Version;
import java.time.Instant;
import java.util.UUID;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Entity
@Table(name = "users", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class User {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    @Column(name = "email", unique = true, length = 255)
    private String email;

    @Column(name = "password_hash", nullable = false, length = 255)
    private String passwordHash;

    @Column(name = "full_name", nullable = false, length = 150)
    private String fullName;

    @Column(name = "phone", length = 30)
    private String phone;

    // Non-null only after PlasGate SMS OTP verification; enables phone login and SMS reset.
    @Column(name = "phone_verified_at")
    private Instant phoneVerifiedAt;

    public boolean isPhoneVerified() {
        return phoneVerifiedAt != null;
    }

    @Enumerated(EnumType.STRING)
    @Column(name = "role", nullable = false, length = 20)
    private UserRole role;

    @Enumerated(EnumType.STRING)
    @Column(name = "account_status", nullable = false, length = 20)
    private AccountStatus accountStatus = AccountStatus.ACTIVE;

    // Stored as lowercase 'km' or 'en' to satisfy chk_users_language.
    @Column(name = "language_preference", length = 5)
    private String languagePreference = "km";

    // Incremented on password reset/suspension to revoke prior JWTs.
    @Column(name = "token_version", nullable = false)
    private long tokenVersion = 0L;

    // Optimistic lock version preventing stale user overwrites.
    @Version
    @Column(name = "version", nullable = false)
    private long version = 0L;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @PrePersist
    void prePersist() {
        if (this.accountStatus == null) {
            this.accountStatus = AccountStatus.ACTIVE;
        }
        if (this.languagePreference == null || this.languagePreference.isBlank()) {
            this.languagePreference = "km";
        }
        if (this.createdAt == null) {
            this.createdAt = Instant.now();
        }
    }
}
