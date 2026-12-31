package com.smartrobor.backend.auth.service;

import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.RegisterOtpResponse;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.ResendRegistrationOtpRequest;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.auth.dto.VerifyRegistrationOtpRequest;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.RegistrationEmailOtp;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.RegistrationEmailOtpRepository;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.validation.PasswordPolicy;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.TooManyRequestsException;
import com.smartrobor.backend.security.JwtService;
import java.security.SecureRandom;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.Locale;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** 2-step email OTP signup; creates users only after verification. */
@Service
public class RegistrationOtpService {

    private static final SecureRandom SECURE_RANDOM = new SecureRandom();
    private static final Base64.Encoder BASE64_URL = Base64.getUrlEncoder().withoutPadding();

    private final RegistrationEmailOtpRepository otpRepository;
    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final EmailOtpSender emailOtpSender;
    private final AuthOtpProperties otpProperties;
    private final Clock clock;

    @Autowired
    public RegistrationOtpService(
            RegistrationEmailOtpRepository otpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService,
            EmailOtpSender emailOtpSender,
            AuthOtpProperties otpProperties
    ) {
        this(otpRepository, userRepository, passwordEncoder, jwtService, emailOtpSender, otpProperties, Clock.systemUTC());
    }

    RegistrationOtpService(
            RegistrationEmailOtpRepository otpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService,
            EmailOtpSender emailOtpSender,
            AuthOtpProperties otpProperties,
            Clock clock
    ) {
        this.otpRepository = otpRepository;
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.emailOtpSender = emailOtpSender;
        this.otpProperties = otpProperties;
        this.clock = clock;
    }

    @Transactional
    public int purgeExpiredRegistrations() {
        Instant now = Instant.now(clock);
        return otpRepository.deleteExpiredOutsideCooldown(
                now,
                now.minusSeconds(otpProperties.getResendCooldownSeconds())
        );
    }

    @Transactional
    public RegisterOtpResponse requestOtp(RegisterRequest request) {
        PasswordPolicy.validateForRegistration(request.password());

        String normalizedEmail = normalizeEmail(request.email());
        UserRole requestedRole = request.role() != null ? request.role() : UserRole.ENTREPRENEUR;
        // Block self-registration as ADMIN.
        if (requestedRole == UserRole.ADMIN) {
            throw new ForbiddenException("Admin accounts cannot be self-registered");
        }

        String normalizedFullName = request.fullName() != null ? request.fullName().trim() : "";
        if (normalizedFullName.isEmpty()) {
            throw new BadRequestException("Full name is required");
        }

        // Serialize per-email dispatch to enforce cooldown.
        otpRepository.acquireEmailDispatchLock(normalizedEmail);

        if (userRepository.existsByEmailIgnoreCase(normalizedEmail)) {
            throw new ConflictException("An account with this email already exists");
        }

        Instant now = Instant.now(clock);
        // Keep expired rows until cooldown ends.
        otpRepository.deleteExpiredOutsideCooldown(
                now,
                now.minusSeconds(otpProperties.getResendCooldownSeconds())
        );

        otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc(normalizedEmail)
                .ifPresent(latest -> enforceResendCooldown(latest, now));

        String normalizedLanguage = normalizeLanguage(request.languagePreference());
        String otpCode = generateSixDigitCode();
        String registrationId = generateRegistrationId();

        Instant registrationExpiresAt = now.plusSeconds(otpProperties.getRegistrationLifetimeSeconds());
        Instant otpExpiresAt = minInstant(now.plusSeconds(otpProperties.getExpirySeconds()), registrationExpiresAt);
        int effectiveExpirySeconds = (int) Math.max(1L, Duration.between(now, otpExpiresAt).toSeconds());

        // Insert per-attempt row so concurrent signups stay isolated.
        RegistrationEmailOtp pending = new RegistrationEmailOtp();
        pending.setRegistrationId(registrationId);
        pending.setEmail(normalizedEmail);
        // Store BCrypt hashes only (never raw password or OTP).
        pending.setPasswordHash(passwordEncoder.encode(request.password()));
        pending.setFullName(normalizedFullName);
        pending.setPhone(trimToNull(request.phone()));
        pending.setRole(requestedRole);
        pending.setLanguagePreference(normalizedLanguage);
        pending.setOtpHash(passwordEncoder.encode(otpCode));
        pending.setAttemptCount(0);
        pending.setMaxAttempts(otpProperties.getMaxAttempts());
        pending.setResendCount(0);
        pending.setLastSentAt(now);
        pending.setExpiresAt(otpExpiresAt);
        pending.setRegistrationExpiresAt(registrationExpiresAt);
        pending.setCreatedAt(now);
        pending.setUpdatedAt(now);

        try {
            otpRepository.saveAndFlush(pending);
        } catch (DataIntegrityViolationException ex) {
            throw new TooManyRequestsException("A verification code was just requested. Please try again shortly.");
        }

        // Send inside tx so SMTP failure rolls back the row.
        emailOtpSender.sendRegistrationOtp(
                normalizedEmail,
                normalizedFullName,
                otpCode,
                normalizedLanguage,
                effectiveExpirySeconds
        );

        return new RegisterOtpResponse(
                registrationId,
                normalizedEmail,
                effectiveExpirySeconds,
                otpProperties.getResendCooldownSeconds()
        );
    }

    @Transactional(noRollbackFor = {BadRequestException.class, ConflictException.class})
    public RegisterOtpResponse resendOtp(ResendRegistrationOtpRequest request) {
        String normalizedEmail = normalizeEmail(request.email());
        String registrationId = normalizeRegistrationId(request.registrationId());

        // Acquire same per-email tx lock before checking state/cooldown.
        otpRepository.acquireEmailDispatchLock(normalizedEmail);

        if (userRepository.existsByEmailIgnoreCase(normalizedEmail)) {
            otpRepository.deleteByEmailIgnoreCase(normalizedEmail);
            throw new ConflictException("An account with this email already exists");
        }

        RegistrationEmailOtp pending = otpRepository
                .findByRegistrationIdAndEmailForUpdate(registrationId, normalizedEmail)
                .orElseThrow(() -> new BadRequestException(
                        "No pending registration found for this email. Please start registration again."
                ));

        Instant now = Instant.now(clock);
        if (!now.isBefore(pending.getRegistrationExpiresAt())) {
            // Keep expired row until cooldown ends.
            if (!isWithinCooldown(pending, now)) {
                otpRepository.delete(pending);
                otpRepository.flush();
            }
            throw new BadRequestException("Pending registration has expired. Please start registration again.");
        }

        // Enforce cooldown on this attempt and latest email dispatch.
        enforceResendCooldown(pending, now);
        otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc(normalizedEmail)
                .ifPresent(latest -> enforceResendCooldown(latest, now));

        // Cap OTP expiry to registration_expires_at.
        Instant newOtpExpiresAt = minInstant(
                now.plusSeconds(otpProperties.getExpirySeconds()),
                pending.getRegistrationExpiresAt()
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

        otpRepository.saveAndFlush(pending);

        emailOtpSender.sendRegistrationOtp(
                normalizedEmail,
                pending.getFullName(),
                otpCode,
                pending.getLanguagePreference(),
                effectiveExpirySeconds
        );

        return new RegisterOtpResponse(
                registrationId,
                normalizedEmail,
                effectiveExpirySeconds,
                otpProperties.getResendCooldownSeconds()
        );
    }

    // Keep attemptCount and cleanup writes on BadRequestException.
    @Transactional(noRollbackFor = {BadRequestException.class, ConflictException.class})
    public AuthResponse verifyOtp(VerifyRegistrationOtpRequest request) {
        String normalizedEmail = normalizeEmail(request.email());
        String registrationId = normalizeRegistrationId(request.registrationId());

        // Match lock order with request/resend to avoid deadlocks.
        otpRepository.acquireEmailDispatchLock(normalizedEmail);

        RegistrationEmailOtp pending = otpRepository
                .findByRegistrationIdAndEmailForUpdate(registrationId, normalizedEmail)
                .orElseThrow(() -> new BadRequestException("Verification code is invalid or expired"));

        Instant now = Instant.now(clock);
        if (!now.isBefore(pending.getRegistrationExpiresAt())) {
            if (!isWithinCooldown(pending, now)) {
                otpRepository.delete(pending);
                otpRepository.flush();
            }
            throw new BadRequestException("Pending registration has expired. Please start registration again.");
        }

        if (now.isAfter(pending.getExpiresAt())) {
            throw new BadRequestException("Verification code has expired. Please request a new code.");
        }

        if (pending.getAttemptCount() >= pending.getMaxAttempts()) {
            throw new TooManyRequestsException("Too many failed verification attempts. Please request a new code.");
        }

        if (!passwordEncoder.matches(request.otpCode(), pending.getOtpHash())) {
            pending.setAttemptCount(pending.getAttemptCount() + 1);
            pending.setUpdatedAt(now);
            otpRepository.saveAndFlush(pending);
            throw new BadRequestException("Invalid verification code");
        }

        if (userRepository.existsByEmailIgnoreCase(normalizedEmail)) {
            otpRepository.deleteByEmailIgnoreCase(normalizedEmail);
            otpRepository.flush();
            throw new ConflictException("An account with this email already exists");
        }

        User user = new User();
        user.setEmail(normalizedEmail);
        // Copy existing BCrypt hash directly (no double-hashing).
        user.setPasswordHash(pending.getPasswordHash());
        user.setFullName(pending.getFullName());
        user.setPhone(pending.getPhone());
        user.setRole(pending.getRole());
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference(pending.getLanguagePreference());

        User saved;
        try {
            saved = userRepository.saveAndFlush(user);
        } catch (DataIntegrityViolationException ex) {
            throw new ConflictException("An account with this email already exists");
        }

        // Clear all pending signups for this email once activated.
        otpRepository.deleteByEmailIgnoreCase(normalizedEmail);
        otpRepository.flush();

        String token = jwtService.generateToken(saved);
        return AuthResponse.bearer(token, jwtService.getExpirationMs(), UserProfileResponse.from(saved));
    }

    private boolean isWithinCooldown(RegistrationEmailOtp row, Instant now) {
        return now.isBefore(row.getLastSentAt().plusSeconds(otpProperties.getResendCooldownSeconds()));
    }

    private void enforceResendCooldown(RegistrationEmailOtp latest, Instant now) {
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

    private String generateRegistrationId() {
        byte[] bytes = new byte[24];
        SECURE_RANDOM.nextBytes(bytes);
        return BASE64_URL.encodeToString(bytes);
    }

    private String normalizeRegistrationId(String registrationId) {
        if (registrationId == null || registrationId.isBlank()) {
            throw new BadRequestException("Registration ID is required");
        }
        return registrationId.trim();
    }

    private String normalizeEmail(String email) {
        if (email == null || email.isBlank()) {
            throw new BadRequestException("Email is required");
        }
        return email.trim().toLowerCase(Locale.ROOT);
    }

    private String normalizeLanguage(String languagePreference) {
        if (languagePreference == null || languagePreference.isBlank()) {
            return "km";
        }
        String normalized = languagePreference.trim().toLowerCase(Locale.ROOT);
        if (!normalized.equals("km") && !normalized.equals("en")) {
            throw new BadRequestException("Language preference must be 'km' or 'en'");
        }
        return normalized;
    }

    private String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }
}
