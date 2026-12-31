package com.smartrobor.backend.auth.repository;

import com.smartrobor.backend.auth.model.RegistrationEmailOtp;
import jakarta.persistence.LockModeType;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface RegistrationEmailOtpRepository extends JpaRepository<RegistrationEmailOtp, UUID> {

    // Per-email tx advisory lock to serialize OTP requests.
    @Query(
            value = "select 1 from (select pg_advisory_xact_lock(hashtextextended('smartrobor:reg_otp:' || lower(:email), 0))) as email_lock",
            nativeQuery = true
    )
    Integer acquireEmailDispatchLock(@Param("email") String email);

    Optional<RegistrationEmailOtp> findTopByEmailIgnoreCaseOrderByLastSentAtDesc(String email);

    // Lock this specific signup attempt.
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select o from RegistrationEmailOtp o where o.registrationId = :registrationId and lower(o.email) = lower(:email)")
    Optional<RegistrationEmailOtp> findByRegistrationIdAndEmailForUpdate(
            @Param("registrationId") String registrationId,
            @Param("email") String email
    );

    void deleteByEmailIgnoreCase(String email);

    // Purge only after both lifetime and cooldown expire.
    @Modifying
    @Query("delete from RegistrationEmailOtp o "
            + "where o.registrationExpiresAt <= :registrationCutoff and o.lastSentAt <= :cooldownCutoff")
    int deleteExpiredOutsideCooldown(
            @Param("registrationCutoff") Instant registrationCutoff,
            @Param("cooldownCutoff") Instant cooldownCutoff
    );
}
