package com.smartrobor.backend.auth.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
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

@Entity
@Table(name = "registration_email_otps", schema = "public")
@Getter
@Setter
@NoArgsConstructor
public class RegistrationEmailOtp {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(name = "id", nullable = false, updatable = false)
    private UUID id;

    // Opaque ID scoping resend/verify to this signup attempt.
    @Column(name = "registration_id", nullable = false, unique = true, length = 64)
    private String registrationId;

    @Column(name = "email", length = 255)
    private String email;

    @Column(name = "password_hash", nullable = false, length = 255)
    private String passwordHash;

    @Column(name = "full_name", nullable = false, length = 150)
    private String fullName;

    @Column(name = "phone", length = 30)
    private String phone;

    @Enumerated(EnumType.STRING)
    @Column(name = "otp_channel", nullable = false, length = 10)
    private OtpChannel otpChannel = OtpChannel.EMAIL;

    @Enumerated(EnumType.STRING)
    @Column(name = "role", nullable = false, length = 20)
    private UserRole role = UserRole.ENTREPRENEUR;

    @Column(name = "language_preference", nullable = false, length = 5)
    private String languagePreference = "km";

    @Column(name = "otp_hash", nullable = false, length = 255)
    private String otpHash;

    @Column(name = "attempt_count", nullable = false)
    private int attemptCount = 0;

    @Column(name = "max_attempts", nullable = false)
    private int maxAttempts = 5;

    @Column(name = "resend_count", nullable = false)
    private int resendCount = 0;

    @Column(name = "last_sent_at", nullable = false)
    private Instant lastSentAt;

    @Column(name = "expires_at", nullable = false)
    private Instant expiresAt;

    // Hard expiry cap independent of resends.
    @Column(name = "registration_expires_at", nullable = false)
    private Instant registrationExpiresAt;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    @PrePersist
    void prePersist() {
        Instant now = Instant.now();
        if (this.role == null) {
            this.role = UserRole.ENTREPRENEUR;
        }
        if (this.languagePreference == null || this.languagePreference.isBlank()) {
            this.languagePreference = "km";
        }
        if (this.createdAt == null) {
            this.createdAt = now;
        }
        if (this.updatedAt == null) {
            this.updatedAt = now;
        }
        if (this.lastSentAt == null) {
            this.lastSentAt = now;
        }
    }

    @PreUpdate
    void preUpdate() {
        if (this.updatedAt == null) {
            this.updatedAt = Instant.now();
        }
    }
}
