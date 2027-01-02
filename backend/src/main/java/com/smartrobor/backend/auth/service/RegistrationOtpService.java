package com.smartrobor.backend.auth.service;

import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.RegisterOtpResponse;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.ResendRegistrationOtpRequest;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.auth.dto.VerifyRegistrationOtpRequest;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.OtpChannel;
import com.smartrobor.backend.auth.model.RegistrationEmailOtp;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.RegistrationEmailOtpRepository;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.validation.PasswordPolicy;
import com.smartrobor.backend.auth.validation.PhoneNumberNormalizer;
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
import java.util.Map;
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
    private final SmsOtpSender smsOtpSender;
    private final AuthOtpProperties otpProperties;
    private final Clock clock;

    @Autowired
    public RegistrationOtpService(
            RegistrationEmailOtpRepository otpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService,
            EmailOtpSender emailOtpSender,
            SmsOtpSender smsOtpSender,
            AuthOtpProperties otpProperties
    ) {
        this(otpRepository, userRepository, passwordEncoder, jwtService, emailOtpSender, smsOtpSender, otpProperties, Clock.systemUTC());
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
        this(otpRepository, userRepository, passwordEncoder, jwtService, emailOtpSender, new MockSmsOtpSender(), otpProperties, clock);
    }

    RegistrationOtpService(
            RegistrationEmailOtpRepository otpRepository,
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService,
            EmailOtpSender emailOtpSender,
            SmsOtpSender smsOtpSender,
            AuthOtpProperties otpProperties,
            Clock clock
    ) {
        this.otpRepository = otpRepository;
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.emailOtpSender = emailOtpSender;
        this.smsOtpSender = smsOtpSender;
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

        boolean hasEmail = request.email() != null && !request.email().isBlank();
        boolean hasPhone = request.phone() != null && !request.phone().isBlank();
        // Auto-detect SMS when only a phone number is supplied; keep EMAIL default otherwise.
        OtpChannel channel = request.verificationChannel() != null
                ? request.verificationChannel()
                : (!hasEmail && hasPhone ? OtpChannel.SMS : OtpChannel.EMAIL);
        UserRole requestedRole = request.role() != null ? request.role() : UserRole.ENTREPRENEUR;
        // Block self-registration as ADMIN.
        if (requestedRole == UserRole.ADMIN) {
            throw new ForbiddenException("Admin accounts cannot be self-registered");
        }

        String normalizedFullName = request.fullName() != null ? request.fullName().trim() : "";
        if (normalizedFullName.isEmpty()) {
            throw new BadRequestException("Full name is required");
        }

        String normalizedEmail;
        String storedPhone;
        if (channel == OtpChannel.SMS) {
            // Defense-in-depth: direct service callers cannot bind an unverified email to an SMS signup.
            if (hasEmail) {
                throw new BadRequestException(
                        "Validation failed",
                        Map.of("email", "Email cannot be included when registering with SMS verification")
                );
            }
            if (!hasPhone) {
                throw new BadRequestException("Phone number is required for SMS verification");
            }
            storedPhone = PhoneNumberNormalizer.normalize(request.phone());
            normalizedEmail = null;
        } else {
            normalizedEmail = normalizeEmail(request.email());
            storedPhone = trimToNull(request.phone());
        }

        // Single-channel advisory lock: EMAIL locks normalized email, SMS locks canonical phone.
        if (channel == OtpChannel.EMAIL) {
            otpRepository.acquireEmailDispatchLock(normalizedEmail);
        } else {
            otpRepository.acquirePhoneDispatchLock(storedPhone);
        }

        if (channel == OtpChannel.EMAIL && userRepository.existsByEmailIgnoreCase(normalizedEmail)) {
            throw new ConflictException("An account with this email already exists");
        }
        if (channel == OtpChannel.SMS && userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull(storedPhone)) {
            throw new ConflictException("An account with this phone number already exists");
        }

        Instant now = Instant.now(clock);
        // Keep expired rows until cooldown ends.
        otpRepository.deleteExpiredOutsideCooldown(
                now,
                now.minusSeconds(otpProperties.getResendCooldownSeconds())
        );

        // Cooldown checks are scoped by channel so optional EMAIL contact phones never block SMS OTPs.
        if (channel == OtpChannel.EMAIL) {
            otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(normalizedEmail, OtpChannel.EMAIL)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        } else {
            otpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(storedPhone, OtpChannel.SMS)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        }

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
        pending.setPhone(storedPhone);
        pending.setOtpChannel(channel);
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

        // Send inside tx so SMTP/SMS gateway failure rolls back the pending row.
        dispatchOtp(channel, normalizedEmail, storedPhone, normalizedFullName, otpCode, normalizedLanguage, effectiveExpirySeconds);

        return new RegisterOtpResponse(
                registrationId,
                normalizedEmail,
                channel == OtpChannel.SMS ? storedPhone : null,
                channel,
                effectiveExpirySeconds,
                otpProperties.getResendCooldownSeconds()
        );
    }

    @Transactional(noRollbackFor = {BadRequestException.class, ConflictException.class})
    public RegisterOtpResponse resendOtp(ResendRegistrationOtpRequest request) {
        boolean byPhone = request.phone() != null && !request.phone().isBlank();
        String registrationId = normalizeRegistrationId(request.registrationId());
        String normalizedEmail = byPhone ? null : normalizeEmail(request.email());
        String canonicalPhone = byPhone ? PhoneNumberNormalizer.normalize(request.phone()) : null;

        // Lock strictly on the identifier being resent so phone-only resends never acquire email locks.
        // Duplicate-account cleanup is channel-scoped so an EMAIL signup holding the same optional
        // contact phone survives SMS conflicts (and vice versa).
        if (byPhone) {
            otpRepository.acquirePhoneDispatchLock(canonicalPhone);
            if (userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull(canonicalPhone)) {
                otpRepository.deleteByPhoneAndOtpChannel(canonicalPhone, OtpChannel.SMS);
                throw new ConflictException("An account with this phone number already exists");
            }
        } else {
            otpRepository.acquireEmailDispatchLock(normalizedEmail);
            if (userRepository.existsByEmailIgnoreCase(normalizedEmail)) {
                otpRepository.deleteByEmailIgnoreCaseAndOtpChannel(normalizedEmail, OtpChannel.EMAIL);
                throw new ConflictException("An account with this email already exists");
            }
        }

        RegistrationEmailOtp pending = (byPhone
                ? otpRepository.findByRegistrationIdAndPhoneAndOtpChannelForUpdate(
                        registrationId, canonicalPhone, OtpChannel.SMS)
                : otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate(
                        registrationId, normalizedEmail, OtpChannel.EMAIL))
                .orElseThrow(() -> new BadRequestException(
                        byPhone
                                ? "No pending registration found for this phone number. Please start registration again."
                                : "No pending registration found for this email. Please start registration again."
                ));

        Instant now = Instant.now(clock);
        OtpChannel channel = pending.getOtpChannel() != null ? pending.getOtpChannel() : OtpChannel.EMAIL;
        // Verify channel ownership and block legacy mixed-contact SMS rows before any expiry delete
        // so cross-channel callers cannot leak expiry state or remove the other channel's row.
        if (byPhone && channel != OtpChannel.SMS) {
            throw new BadRequestException(
                    "No pending registration found for this phone number. Please start registration again."
            );
        }
        if (!byPhone && channel != OtpChannel.EMAIL) {
            throw new BadRequestException(
                    "No pending registration found for this email. Please start registration again."
            );
        }
        if (isLegacyMixedSmsRegistration(pending, channel)) {
            rejectLegacyMixedSmsRegistration(pending, now);
        }

        if (!now.isBefore(pending.getRegistrationExpiresAt())) {
            // Keep expired row until cooldown ends.
            if (!isWithinCooldown(pending, now)) {
                otpRepository.delete(pending);
                otpRepository.flush();
            }
            throw new BadRequestException("Pending registration has expired. Please start registration again.");
        }

        // Enforce cooldown strictly within the active OTP channel.
        enforceResendCooldown(pending, now);
        if (byPhone) {
            otpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(canonicalPhone, OtpChannel.SMS)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        } else {
            otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(normalizedEmail, OtpChannel.EMAIL)
                    .ifPresent(latest -> enforceResendCooldown(latest, now));
        }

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

        String targetEmail = pending.getEmail();
        String targetPhone = byPhone ? canonicalPhone : pending.getPhone();
        dispatchOtp(channel, targetEmail, targetPhone, pending.getFullName(), otpCode, pending.getLanguagePreference(), effectiveExpirySeconds);

        return new RegisterOtpResponse(
                registrationId,
                targetEmail,
                channel == OtpChannel.SMS ? targetPhone : null,
                channel,
                effectiveExpirySeconds,
                otpProperties.getResendCooldownSeconds()
        );
    }

    // Keep attemptCount and cleanup writes on BadRequestException.
    @Transactional(noRollbackFor = {BadRequestException.class, ConflictException.class})
    public AuthResponse verifyOtp(VerifyRegistrationOtpRequest request) {
        boolean byPhone = request.phone() != null && !request.phone().isBlank();
        String registrationId = normalizeRegistrationId(request.registrationId());
        String normalizedEmail = byPhone ? null : normalizeEmail(request.email());
        String canonicalPhone = byPhone ? PhoneNumberNormalizer.normalize(request.phone()) : null;

        // Match lock order with request/resend to avoid deadlocks.
        if (byPhone) {
            otpRepository.acquirePhoneDispatchLock(canonicalPhone);
        } else {
            otpRepository.acquireEmailDispatchLock(normalizedEmail);
        }

        RegistrationEmailOtp pending = (byPhone
                ? otpRepository.findByRegistrationIdAndPhoneAndOtpChannelForUpdate(
                        registrationId, canonicalPhone, OtpChannel.SMS)
                : otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate(
                        registrationId, normalizedEmail, OtpChannel.EMAIL))
                .orElseThrow(() -> new BadRequestException("Verification code is invalid or expired"));

        Instant now = Instant.now(clock);
        OtpChannel channel = pending.getOtpChannel() != null ? pending.getOtpChannel() : OtpChannel.EMAIL;
        // Verify channel ownership and block legacy mixed-contact SMS rows before expiry/attempt checks.
        if ((byPhone && channel != OtpChannel.SMS) || (!byPhone && channel != OtpChannel.EMAIL)) {
            throw new BadRequestException("Verification code is invalid or expired");
        }
        if (isLegacyMixedSmsRegistration(pending, channel)) {
            rejectLegacyMixedSmsRegistration(pending, now);
        }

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

        String pendingEmail = pending.getEmail();
        if (channel == OtpChannel.EMAIL && pendingEmail != null && userRepository.existsByEmailIgnoreCase(pendingEmail)) {
            otpRepository.deleteByEmailIgnoreCaseAndOtpChannel(pendingEmail, OtpChannel.EMAIL);
            otpRepository.flush();
            throw new ConflictException("An account with this email already exists");
        }

        String targetPhone = byPhone ? canonicalPhone : pending.getPhone();
        if (channel == OtpChannel.SMS && targetPhone != null) {
            if (userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull(targetPhone)) {
                otpRepository.deleteByPhoneAndOtpChannel(targetPhone, OtpChannel.SMS);
                otpRepository.flush();
                throw new ConflictException("An account with this phone number already exists");
            }
        }

        User user = new User();
        // Defense-in-depth: SMS verification never binds an email; EMAIL verification never sets phoneVerifiedAt.
        user.setEmail(channel == OtpChannel.SMS ? null : pendingEmail);
        // Copy existing BCrypt hash directly (no double-hashing).
        user.setPasswordHash(pending.getPasswordHash());
        user.setFullName(pending.getFullName());
        user.setPhone(targetPhone);
        user.setPhoneVerifiedAt(channel == OtpChannel.SMS && targetPhone != null ? now : null);
        user.setRole(pending.getRole());
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference(pending.getLanguagePreference());

        User saved;
        try {
            saved = userRepository.saveAndFlush(user);
        } catch (DataIntegrityViolationException ex) {
            String conflictMsg = channel == OtpChannel.SMS
                    ? "An account with this phone number already exists"
                    : "An account with this email already exists";
            throw new ConflictException(conflictMsg);
        }

        // Clear only pending signups on the verified channel so the other channel survives intact.
        if (channel == OtpChannel.EMAIL && pendingEmail != null) {
            otpRepository.deleteByEmailIgnoreCaseAndOtpChannel(pendingEmail, OtpChannel.EMAIL);
        }
        if (channel == OtpChannel.SMS && targetPhone != null) {
            otpRepository.deleteByPhoneAndOtpChannel(targetPhone, OtpChannel.SMS);
        }
        otpRepository.flush();

        String token = jwtService.generateToken(saved);
        return AuthResponse.bearer(token, jwtService.getExpirationMs(), UserProfileResponse.from(saved));
    }

    private void dispatchOtp(
            OtpChannel channel,
            String email,
            String phone,
            String fullName,
            String otpCode,
            String language,
            int expirySeconds
    ) {
        if (channel == OtpChannel.SMS) {
            smsOtpSender.sendRegistrationOtp(phone, fullName, otpCode, language, expirySeconds);
            return;
        }
        emailOtpSender.sendRegistrationOtp(email, fullName, otpCode, language, expirySeconds);
    }

    private boolean isLegacyMixedSmsRegistration(RegistrationEmailOtp pending, OtpChannel channel) {
        return channel == OtpChannel.SMS && pending.getEmail() != null && !pending.getEmail().isBlank();
    }

    // Delete invalid legacy mixed rows only after cooldown ends so callers cannot bypass resend throttling.
    private void rejectLegacyMixedSmsRegistration(RegistrationEmailOtp pending, Instant now) {
        if (!isWithinCooldown(pending, now)) {
            otpRepository.delete(pending);
            otpRepository.flush();
        }
        throw new BadRequestException(
                "This pending SMS registration includes an unverified email and can no longer be completed. "
                        + "Please register again with either email or phone number."
        );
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
