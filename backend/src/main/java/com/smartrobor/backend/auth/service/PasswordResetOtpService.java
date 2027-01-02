package com.smartrobor.backend.auth.service;

import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.auth.dto.ConfirmPasswordResetRequest;
import com.smartrobor.backend.auth.dto.PasswordResetOtpResponse;
import com.smartrobor.backend.auth.dto.RequestPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.ResendPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyPasswordResetOtpResponse;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.OtpChannel;
import com.smartrobor.backend.auth.model.PasswordResetOtp;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.repository.PasswordResetOtpRepository;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.validation.PasswordPolicy;
import com.smartrobor.backend.auth.validation.PhoneNumberNormalizer;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.TooManyRequestsException;
import java.security.SecureRandom;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.Locale;
import java.util.concurrent.Executor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/** Email OTP password reset with single-use reset token. */
@Service
public class PasswordResetOtpService {

    private static final Logger log = LoggerFactory.getLogger(PasswordResetOtpService.class);
    private static final SecureRandom SECURE_RANDOM = new SecureRandom();
    private static final Base64.Encoder BASE64_URL = Base64.getUrlEncoder().withoutPadding();

    private final PasswordResetOtpRepository resetOtpRepository;
    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final EmailOtpSender emailOtpSender;
    private final SmsOtpSender smsOtpSender;
    private final AuthOtpProperties otpProperties;
    private final Clock clock;
    private final Executor mailExecutor;

    @Autowired
    public PasswordResetOtpService(
            PasswordResetOtpRepository resetOtpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            EmailOtpSender emailOtpSender,
            SmsOtpSender smsOtpSender,
            AuthOtpProperties otpProperties,
            @Qualifier("passwordResetMailExecutor") Executor mailExecutor
    ) {
        this(resetOtpRepository, userRepository, passwordEncoder, emailOtpSender, smsOtpSender, otpProperties, Clock.systemUTC(), mailExecutor);
    }

    PasswordResetOtpService(
            PasswordResetOtpRepository resetOtpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            EmailOtpSender emailOtpSender,
            AuthOtpProperties otpProperties,
            Clock clock
    ) {
        this(resetOtpRepository, userRepository, passwordEncoder, emailOtpSender, new MockSmsOtpSender(), otpProperties, clock, Runnable::run);
    }

    PasswordResetOtpService(
            PasswordResetOtpRepository resetOtpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            EmailOtpSender emailOtpSender,
            AuthOtpProperties otpProperties,
            Clock clock,
            Executor mailExecutor
    ) {
        this(resetOtpRepository, userRepository, passwordEncoder, emailOtpSender, new MockSmsOtpSender(), otpProperties, clock, mailExecutor);
    }

    PasswordResetOtpService(
            PasswordResetOtpRepository resetOtpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            EmailOtpSender emailOtpSender,
            SmsOtpSender smsOtpSender,
            AuthOtpProperties otpProperties,
            Clock clock,
            Executor mailExecutor
    ) {
        this.resetOtpRepository = resetOtpRepository;
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.emailOtpSender = emailOtpSender;
        this.smsOtpSender = smsOtpSender;
        this.otpProperties = otpProperties;
        this.clock = clock;
        this.mailExecutor = mailExecutor;
    }

    @Transactional
    public int purgeExpiredRequests() {
        Instant now = Instant.now(clock);
        return resetOtpRepository.deleteExpiredOutsideCooldown(
                now,
                now.minusSeconds(otpProperties.getResendCooldownSeconds())
        );
    }

    @Transactional
    public PasswordResetOtpResponse requestOtp(RequestPasswordResetOtpRequest request) {
        boolean isSms = request.phone() != null && !request.phone().isBlank();
        OtpChannel channel = isSms ? OtpChannel.SMS : OtpChannel.EMAIL;
        String normalizedEmail = isSms ? null : normalizeEmail(request.email());
        String canonicalPhone = isSms ? PhoneNumberNormalizer.normalize(request.phone()) : null;

        if (isSms) {
            resetOtpRepository.acquirePhoneDispatchLock(canonicalPhone);
        } else {
            resetOtpRepository.acquireEmailDispatchLock(normalizedEmail);
        }

        Instant now = Instant.now(clock);
        // Keep expired rows until cooldown ends.
        resetOtpRepository.deleteExpiredOutsideCooldown(
                now,
                now.minusSeconds(otpProperties.getResendCooldownSeconds())
        );

        // Enforce channel-scoped cooldown before checking account state to match responses.
        if (isSms) {
            resetOtpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(canonicalPhone, OtpChannel.SMS)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        } else {
            resetOtpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(normalizedEmail, OtpChannel.EMAIL)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        }

        User user = isSms
                ? userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull(canonicalPhone).orElse(null)
                : userRepository.findByEmailIgnoreCase(normalizedEmail).orElse(null);
        boolean activeAccount = user != null && user.getAccountStatus() == AccountStatus.ACTIVE;
        String language = resolveLanguage(
                request.languagePreference(),
                activeAccount ? user.getLanguagePreference() : null
        );
        String resetId = generateOpaqueToken(24);
        String otpCode = generateSixDigitCode();

        Instant requestExpiresAt = now.plusSeconds(otpProperties.getRegistrationLifetimeSeconds());
        Instant otpExpiresAt = minInstant(now.plusSeconds(otpProperties.getExpirySeconds()), requestExpiresAt);
        int effectiveExpirySeconds = (int) Math.max(1L, Duration.between(now, otpExpiresAt).toSeconds());

        // Store row with null user_id for unknown/unverified/suspended accounts for uniform behavior.
        PasswordResetOtp pending = new PasswordResetOtp();
        pending.setResetId(resetId);
        pending.setUserId(activeAccount ? user.getId() : null);
        pending.setOtpChannel(channel);
        pending.setEmail(normalizedEmail);
        pending.setPhone(canonicalPhone);
        pending.setOtpHash(passwordEncoder.encode(otpCode));
        pending.setAttemptCount(0);
        pending.setMaxAttempts(otpProperties.getMaxAttempts());
        pending.setResendCount(0);
        pending.setLastSentAt(now);
        pending.setExpiresAt(otpExpiresAt);
        pending.setRequestExpiresAt(requestExpiresAt);
        pending.setCreatedAt(now);
        pending.setUpdatedAt(now);

        resetOtpRepository.saveAndFlush(pending);

        if (activeAccount) {
            schedulePasswordResetDelivery(
                    channel,
                    normalizedEmail,
                    canonicalPhone,
                    user.getFullName(),
                    otpCode,
                    language,
                    effectiveExpirySeconds
            );
        }

        return new PasswordResetOtpResponse(
                resetId,
                normalizedEmail,
                canonicalPhone,
                channel,
                effectiveExpirySeconds,
                otpProperties.getResendCooldownSeconds()
        );
    }

    @Transactional(noRollbackFor = BadRequestException.class)
    public PasswordResetOtpResponse resendOtp(ResendPasswordResetOtpRequest request) {
        boolean isSms = request.phone() != null && !request.phone().isBlank();
        OtpChannel channel = isSms ? OtpChannel.SMS : OtpChannel.EMAIL;
        String normalizedEmail = isSms ? null : normalizeEmail(request.email());
        String canonicalPhone = isSms ? PhoneNumberNormalizer.normalize(request.phone()) : null;
        String resetId = normalizeToken(request.resetId(), "Reset ID is required");

        if (isSms) {
            resetOtpRepository.acquirePhoneDispatchLock(canonicalPhone);
        } else {
            resetOtpRepository.acquireEmailDispatchLock(normalizedEmail);
        }

        PasswordResetOtp pending = (isSms
                ? resetOtpRepository.findByResetIdAndPhoneAndOtpChannelForUpdate(resetId, canonicalPhone, OtpChannel.SMS)
                : resetOtpRepository.findByResetIdAndEmailAndOtpChannelForUpdate(resetId, normalizedEmail, OtpChannel.EMAIL))
                .orElseThrow(() -> new BadRequestException(
                        "Password reset session is invalid or expired. Please request a new code."
                ));

        if (pending.getOtpVerifiedAt() != null) {
            throw new BadRequestException(
                    "Verification code has already been used. Please set your new password or start again."
            );
        }

        Instant now = Instant.now(clock);
        if (!now.isBefore(pending.getRequestExpiresAt())) {
            if (!isWithinCooldown(pending, now)) {
                resetOtpRepository.delete(pending);
                resetOtpRepository.flush();
            }
            throw new BadRequestException("Password reset session has expired. Please start again.");
        }

        enforceResendCooldown(pending, now);
        if (isSms) {
            resetOtpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(canonicalPhone, OtpChannel.SMS)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        } else {
            resetOtpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(normalizedEmail, OtpChannel.EMAIL)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        }

        Instant newOtpExpiresAt = minInstant(
                now.plusSeconds(otpProperties.getExpirySeconds()),
                pending.getRequestExpiresAt()
        );
        int effectiveExpirySeconds = (int) Math.max(1L, Duration.between(now, newOtpExpiresAt).toSeconds());
        String otpCode = generateSixDigitCode();

        pending.setOtpHash(passwordEncoder.encode(otpCode));
        pending.setAttemptCount(0);
        pending.setMaxAttempts(otpProperties.getMaxAttempts());
        pending.setResendCount(pending.getResendCount() + 1);
        pending.setLastSentAt(now);
        pending.setExpiresAt(newOtpExpiresAt);
        pending.setUpdatedAt(now);

        resetOtpRepository.saveAndFlush(pending);

        // Return the same 200 even if user is missing/suspended; only notify active users.
        User user = pending.getUserId() != null ? userRepository.findById(pending.getUserId()).orElse(null) : null;
        if (user != null && user.getAccountStatus() == AccountStatus.ACTIVE) {
            schedulePasswordResetDelivery(
                    channel,
                    normalizedEmail,
                    canonicalPhone,
                    user.getFullName(),
                    otpCode,
                    resolveLanguage(null, user.getLanguagePreference()),
                    effectiveExpirySeconds
            );
        }

        return new PasswordResetOtpResponse(
                resetId,
                normalizedEmail,
                canonicalPhone,
                channel,
                effectiveExpirySeconds,
                otpProperties.getResendCooldownSeconds()
        );
    }

    @Transactional(noRollbackFor = BadRequestException.class)
    public VerifyPasswordResetOtpResponse verifyOtp(VerifyPasswordResetOtpRequest request) {
        boolean isSms = request.phone() != null && !request.phone().isBlank();
        OtpChannel channel = isSms ? OtpChannel.SMS : OtpChannel.EMAIL;
        String normalizedEmail = isSms ? null : normalizeEmail(request.email());
        String canonicalPhone = isSms ? PhoneNumberNormalizer.normalize(request.phone()) : null;
        String resetId = normalizeToken(request.resetId(), "Reset ID is required");

        if (isSms) {
            resetOtpRepository.acquirePhoneDispatchLock(canonicalPhone);
        } else {
            resetOtpRepository.acquireEmailDispatchLock(normalizedEmail);
        }

        PasswordResetOtp pending = (isSms
                ? resetOtpRepository.findByResetIdAndPhoneAndOtpChannelForUpdate(resetId, canonicalPhone, OtpChannel.SMS)
                : resetOtpRepository.findByResetIdAndEmailAndOtpChannelForUpdate(resetId, normalizedEmail, OtpChannel.EMAIL))
                .orElseThrow(() -> new BadRequestException("Verification code is invalid or expired"));

        if (pending.getOtpVerifiedAt() != null) {
            throw new BadRequestException("Verification code has already been used");
        }

        Instant now = Instant.now(clock);
        if (!now.isBefore(pending.getRequestExpiresAt())) {
            if (!isWithinCooldown(pending, now)) {
                resetOtpRepository.delete(pending);
                resetOtpRepository.flush();
            }
            throw new BadRequestException("Password reset session has expired. Please start again.");
        }

        if (now.isAfter(pending.getExpiresAt())) {
            throw new BadRequestException("Verification code has expired. Please request a new code.");
        }

        if (pending.getAttemptCount() >= pending.getMaxAttempts()) {
            throw new TooManyRequestsException("Too many failed verification attempts. Please request a new code.");
        }

        // Always run BCrypt match to keep timing uniform across account states.
        boolean codeMatches = passwordEncoder.matches(request.otpCode(), pending.getOtpHash());
        User user = pending.getUserId() != null ? userRepository.findById(pending.getUserId()).orElse(null) : null;
        boolean activeAccount = user != null && user.getAccountStatus() == AccountStatus.ACTIVE;

        if (!codeMatches || !activeAccount) {
            pending.setAttemptCount(pending.getAttemptCount() + 1);
            pending.setUpdatedAt(now);
            resetOtpRepository.saveAndFlush(pending);
            throw new BadRequestException("Invalid verification code");
        }

        Instant resetTokenExpiresAt = minInstant(
                now.plusSeconds(otpProperties.getResetTokenLifetimeSeconds()),
                pending.getRequestExpiresAt()
        );
        if (!now.isBefore(resetTokenExpiresAt)) {
            throw new BadRequestException("Password reset session has expired. Please start again.");
        }

        // Single-use 32-byte URL-safe token (43 chars < BCrypt 72B cap).
        String resetToken = generateOpaqueToken(32);
        pending.setOtpVerifiedAt(now);
        pending.setResetTokenHash(passwordEncoder.encode(resetToken));
        pending.setResetTokenExpiresAt(resetTokenExpiresAt);
        pending.setUpdatedAt(now);
        resetOtpRepository.saveAndFlush(pending);

        int effectiveTokenExpirySeconds = (int) Math.max(1L, Duration.between(now, resetTokenExpiresAt).toSeconds());
        return new VerifyPasswordResetOtpResponse(
                resetId,
                normalizedEmail,
                canonicalPhone,
                channel,
                resetToken,
                effectiveTokenExpirySeconds
        );
    }

    @Transactional(noRollbackFor = BadRequestException.class)
    public void confirmReset(ConfirmPasswordResetRequest request) {
        PasswordPolicy.validateForRegistration(request.newPassword());

        boolean isSms = request.phone() != null && !request.phone().isBlank();
        String normalizedEmail = isSms ? null : normalizeEmail(request.email());
        String canonicalPhone = isSms ? PhoneNumberNormalizer.normalize(request.phone()) : null;
        String resetId = normalizeToken(request.resetId(), "Reset ID is required");
        String resetToken = normalizeToken(request.resetToken(), "Reset token is required");

        if (isSms) {
            resetOtpRepository.acquirePhoneDispatchLock(canonicalPhone);
        } else {
            resetOtpRepository.acquireEmailDispatchLock(normalizedEmail);
        }

        PasswordResetOtp pending = (isSms
                ? resetOtpRepository.findByResetIdAndPhoneAndOtpChannelForUpdate(resetId, canonicalPhone, OtpChannel.SMS)
                : resetOtpRepository.findByResetIdAndEmailAndOtpChannelForUpdate(resetId, normalizedEmail, OtpChannel.EMAIL))
                .orElseThrow(() -> new BadRequestException("Password reset session is invalid or expired"));

        if (pending.getUserId() == null
                || pending.getOtpVerifiedAt() == null
                || pending.getResetTokenHash() == null
                || pending.getResetTokenExpiresAt() == null) {
            throw new BadRequestException("Verification code must be verified before resetting your password");
        }

        Instant now = Instant.now(clock);
        if (!now.isBefore(pending.getRequestExpiresAt()) || now.isAfter(pending.getResetTokenExpiresAt())) {
            if (!isWithinCooldown(pending, now)) {
                resetOtpRepository.delete(pending);
                resetOtpRepository.flush();
            }
            throw new BadRequestException("Password reset session has expired. Please start again.");
        }

        if (!passwordEncoder.matches(resetToken, pending.getResetTokenHash())) {
            throw new BadRequestException("Invalid password reset token");
        }

        // Lock user row to serialize with admin status/profile updates.
        User user = userRepository.findByIdForUpdate(pending.getUserId())
                .orElseThrow(() -> new BadRequestException("Password reset session is invalid or expired"));
        if (user.getAccountStatus() != AccountStatus.ACTIVE) {
            throw new ForbiddenException("This account has been suspended");
        }

        // Keep raw password untrimmed and bump tokenVersion to revoke old JWTs.
        user.setPasswordHash(passwordEncoder.encode(request.newPassword()));
        user.setTokenVersion(user.getTokenVersion() + 1L);
        userRepository.saveAndFlush(user);

        // Clear all reset sessions for this user across both channels to block replay.
        resetOtpRepository.deleteByUserId(user.getId());
        if (normalizedEmail != null) {
            resetOtpRepository.deleteByEmailIgnoreCaseAndOtpChannel(normalizedEmail, OtpChannel.EMAIL);
        }
        if (canonicalPhone != null) {
            resetOtpRepository.deleteByPhoneAndOtpChannel(canonicalPhone, OtpChannel.SMS);
        }
        resetOtpRepository.flush();
    }

    // Dispatch SMTP/SMS after commit on background executor to avoid timing leaks.
    private void schedulePasswordResetDelivery(
            OtpChannel channel,
            String recipientEmail,
            String canonicalPhone,
            String fullName,
            String otpCode,
            String language,
            int expirySeconds
    ) {
        Runnable task = () -> {
            try {
                if (channel == OtpChannel.SMS) {
                    smsOtpSender.sendPasswordResetOtp(canonicalPhone, fullName, otpCode, language, expirySeconds);
                } else {
                    emailOtpSender.sendPasswordResetOtp(recipientEmail, fullName, otpCode, language, expirySeconds);
                }
            } catch (RuntimeException ex) {
                log.warn("Async password reset {} OTP delivery failed ({})", channel, ex.getClass().getSimpleName());
            }
        };

        if (TransactionSynchronizationManager.isActualTransactionActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    mailExecutor.execute(task);
                }
            });
            return;
        }
        mailExecutor.execute(task);
    }

    private boolean isWithinCooldown(PasswordResetOtp row, Instant now) {
        return now.isBefore(row.getLastSentAt().plusSeconds(otpProperties.getResendCooldownSeconds()));
    }

    private void enforceResendCooldown(PasswordResetOtp latest, Instant now) {
        Instant nextAllowedAt = latest.getLastSentAt().plusSeconds(otpProperties.getResendCooldownSeconds());
        if (now.isBefore(nextAllowedAt)) {
            long waitSeconds = Math.max(1L, Duration.between(now, nextAllowedAt).toSeconds() + 1L);
            throw new TooManyRequestsException(
                    "Please wait " + waitSeconds + " seconds before requesting a new verification code."
            );
        }
    }

    private Instant minInstant(Instant a, Instant b) {
        return a.isBefore(b) ? a : b;
    }

    private String generateSixDigitCode() {
        return String.format(Locale.ROOT, "%06d", SECURE_RANDOM.nextInt(1_000_000));
    }

    private String generateOpaqueToken(int byteLength) {
        byte[] bytes = new byte[byteLength];
        SECURE_RANDOM.nextBytes(bytes);
        return BASE64_URL.encodeToString(bytes);
    }

    private String normalizeToken(String value, String errorMessage) {
        if (value == null || value.isBlank()) {
            throw new BadRequestException(errorMessage);
        }
        return value.trim();
    }

    private String normalizeEmail(String email) {
        if (email == null || email.isBlank()) {
            throw new BadRequestException("Email is required");
        }
        return email.trim().toLowerCase(Locale.ROOT);
    }

    private String resolveLanguage(String requestedLanguage, String userLanguage) {
        if (requestedLanguage != null && !requestedLanguage.isBlank()) {
            String normalized = requestedLanguage.trim().toLowerCase(Locale.ROOT);
            if ("km".equals(normalized) || "en".equals(normalized)) {
                return normalized;
            }
        }
        if (userLanguage != null && ("km".equalsIgnoreCase(userLanguage) || "en".equalsIgnoreCase(userLanguage))) {
            return userLanguage.toLowerCase(Locale.ROOT);
        }
        return "km";
    }
}
