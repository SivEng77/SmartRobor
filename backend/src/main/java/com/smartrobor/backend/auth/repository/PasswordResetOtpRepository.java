package com.smartrobor.backend.auth.repository;

import com.smartrobor.backend.auth.model.OtpChannel;
import com.smartrobor.backend.auth.model.PasswordResetOtp;
import jakarta.persistence.LockModeType;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface PasswordResetOtpRepository extends JpaRepository<PasswordResetOtp, UUID> {

    // Dedicated per-email tx lock isolated from registration OTP.
    @Query(
            value = "select 1 from (select pg_advisory_xact_lock(hashtextextended('smartrobor:pwd_reset:' || lower(:email), 0))) as email_lock",
            nativeQuery = true
    )
    Integer acquireEmailDispatchLock(@Param("email") String email);

    // Dedicated per-phone tx lock isolated from registration OTP.
    @Query(
            value = "select 1 from (select pg_advisory_xact_lock(hashtextextended('smartrobor:pwd_reset_phone:' || :phone, 0))) as phone_lock",
            nativeQuery = true
    )
    Integer acquirePhoneDispatchLock(@Param("phone") String phone);

    // Channel-scoped cooldown lookups keep EMAIL and SMS reset targets isolated.
    Optional<PasswordResetOtp> findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(
            String email,
            OtpChannel otpChannel
    );

    Optional<PasswordResetOtp> findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(
            String phone,
            OtpChannel otpChannel
    );

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select o from PasswordResetOtp o "
            + "where o.resetId = :resetId and lower(o.email) = lower(:email) and o.otpChannel = :otpChannel")
    Optional<PasswordResetOtp> findByResetIdAndEmailAndOtpChannelForUpdate(
            @Param("resetId") String resetId,
            @Param("email") String email,
            @Param("otpChannel") OtpChannel otpChannel
    );

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select o from PasswordResetOtp o "
            + "where o.resetId = :resetId and o.phone = :phone and o.otpChannel = :otpChannel")
    Optional<PasswordResetOtp> findByResetIdAndPhoneAndOtpChannelForUpdate(
            @Param("resetId") String resetId,
            @Param("phone") String phone,
            @Param("otpChannel") OtpChannel otpChannel
    );

    // Intentionally unscoped by channel so a confirmed password reset invalidates all reset sessions for the user.
    void deleteByUserId(UUID userId);

    void deleteByEmailIgnoreCaseAndOtpChannel(String email, OtpChannel otpChannel);

    void deleteByPhoneAndOtpChannel(String phone, OtpChannel otpChannel);

    @Modifying
    @Query("delete from PasswordResetOtp o "
            + "where o.requestExpiresAt <= :requestCutoff and o.lastSentAt <= :cooldownCutoff")
    int deleteExpiredOutsideCooldown(
            @Param("requestCutoff") Instant requestCutoff,
            @Param("cooldownCutoff") Instant cooldownCutoff
    );
}
