package com.smartrobor.backend.auth.repository;

import com.smartrobor.backend.auth.model.OtpChannel;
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

    // Dedicated per-phone tx advisory lock isolated from email OTP locks.
    @Query(
            value = "select 1 from (select pg_advisory_xact_lock(hashtextextended('smartrobor:reg_otp_phone:' || :phone, 0))) as phone_lock",
            nativeQuery = true
    )
    Integer acquirePhoneDispatchLock(@Param("phone") String phone);

    // Channel-scoped cooldown lookups keep optional EMAIL contact phones isolated from SMS OTPs.
    Optional<RegistrationEmailOtp> findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(
            String email,
            OtpChannel otpChannel
    );

    Optional<RegistrationEmailOtp> findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(
            String phone,
            OtpChannel otpChannel
    );

    // Lock this specific signup attempt within the requested OTP channel only.
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select o from RegistrationEmailOtp o "
            + "where o.registrationId = :registrationId and lower(o.email) = lower(:email) and o.otpChannel = :otpChannel")
    Optional<RegistrationEmailOtp> findByRegistrationIdAndEmailAndOtpChannelForUpdate(
            @Param("registrationId") String registrationId,
            @Param("email") String email,
            @Param("otpChannel") OtpChannel otpChannel
    );

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select o from RegistrationEmailOtp o "
            + "where o.registrationId = :registrationId and o.phone = :phone and o.otpChannel = :otpChannel")
    Optional<RegistrationEmailOtp> findByRegistrationIdAndPhoneAndOtpChannelForUpdate(
            @Param("registrationId") String registrationId,
            @Param("phone") String phone,
            @Param("otpChannel") OtpChannel otpChannel
    );

    // Channel-scoped cleanup avoids deleting unrelated pending signups on the other channel.
    void deleteByEmailIgnoreCaseAndOtpChannel(String email, OtpChannel otpChannel);

    void deleteByPhoneAndOtpChannel(String phone, OtpChannel otpChannel);

    // Purge only after both lifetime and cooldown expire.
    @Modifying
    @Query("delete from RegistrationEmailOtp o "
            + "where o.registrationExpiresAt <= :registrationCutoff and o.lastSentAt <= :cooldownCutoff")
    int deleteExpiredOutsideCooldown(
            @Param("registrationCutoff") Instant registrationCutoff,
            @Param("cooldownCutoff") Instant cooldownCutoff
    );
}
