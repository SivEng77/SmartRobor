package com.smartrobor.backend.auth.service;

import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.LoginRequest;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.auth.validation.PasswordPolicy;
import com.smartrobor.backend.auth.validation.PhoneNumberNormalizer;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.common.exception.UnauthorizedException;
import com.smartrobor.backend.security.JwtService;
import java.util.Locale;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final AuthOtpProperties otpProperties;

    public AuthService(UserRepository userRepository, PasswordEncoder passwordEncoder, JwtService jwtService) {
        this(userRepository, passwordEncoder, jwtService, AuthOtpProperties.directRegisterAllowedDefaults());
    }

    @Autowired
    public AuthService(
            UserRepository userRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService,
            AuthOtpProperties otpProperties
    ) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.otpProperties = otpProperties;
    }

    @Transactional
    public AuthResponse register(RegisterRequest request) {
        // Block direct register when OTP is required.
        if (otpProperties.isRequireForDirectRegister()) {
            throw new BadRequestException(
                    "Email verification via OTP is required. Use /api/v1/auth/register/request-otp and /api/v1/auth/register/verify-otp."
            );
        }
        // Re-enforce password policy in the service layer so direct callers cannot bypass UTF-8 byte validation.
        PasswordPolicy.validateForRegistration(request.password());

        String normalizedEmail = normalizeEmail(request.email());
        if (userRepository.existsByEmailIgnoreCase(normalizedEmail)) {
            throw new ConflictException("An account with this email already exists");
        }

        UserRole requestedRole = request.role() != null ? request.role() : UserRole.ENTREPRENEUR;
        // Block self-elevation to ADMIN on the public registration endpoint.
        if (requestedRole == UserRole.ADMIN) {
            throw new ForbiddenException("Admin accounts cannot be self-registered");
        }

        String normalizedFullName = request.fullName() != null ? request.fullName().trim() : "";
        if (normalizedFullName.isEmpty()) {
            throw new BadRequestException("Full name is required");
        }

        User user = new User();
        user.setEmail(normalizedEmail);
        // Hash exact raw password without trimming or truncating characters.
        user.setPasswordHash(passwordEncoder.encode(request.password()));
        user.setFullName(normalizedFullName);
        user.setPhone(trimToNull(request.phone()));
        user.setRole(requestedRole);
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference(normalizeLanguage(request.languagePreference()));

        User saved;
        try {
            // Flush inside this transaction so concurrent duplicate email races fail cleanly with 409 Conflict.
            saved = userRepository.saveAndFlush(user);
        } catch (DataIntegrityViolationException ex) {
            throw new ConflictException("An account with this email already exists");
        }

        String token = jwtService.generateToken(saved);
        return AuthResponse.bearer(token, jwtService.getExpirationMs(), UserProfileResponse.from(saved));
    }

    @Transactional(readOnly = true)
    public AuthResponse login(LoginRequest request) {
        String rawPassword = request.password();
        boolean isPhoneLogin = request.phone() != null && !request.phone().isBlank();
        String invalidMessage = isPhoneLogin ? "Invalid phone number or password" : "Invalid email or password";
        // Reject missing or >72 UTF-8 byte passwords before BCrypt to prevent 500s and keep invalid-credential responses uniform.
        if (rawPassword == null || rawPassword.isBlank() || PasswordPolicy.exceedsMaxUtf8Bytes(rawPassword)) {
            throw new UnauthorizedException(invalidMessage);
        }

        User user;
        if (isPhoneLogin) {
            String canonicalPhone = PhoneNumberNormalizer.normalize(request.phone());
            // Only SMS-verified phones can sign in so unverified optional contact numbers never hijack accounts.
            user = userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull(canonicalPhone)
                    .orElseThrow(() -> new UnauthorizedException(invalidMessage));
        } else {
            String normalizedEmail = normalizeEmail(request.email());
            user = userRepository.findByEmailIgnoreCase(normalizedEmail)
                    .orElseThrow(() -> new UnauthorizedException(invalidMessage));
        }

        if (!passwordEncoder.matches(rawPassword, user.getPasswordHash())) {
            throw new UnauthorizedException(invalidMessage);
        }

        // Reject suspended accounts explicitly only after verifying credentials.
        if (user.getAccountStatus() != AccountStatus.ACTIVE) {
            throw new ForbiddenException("This account has been suspended");
        }

        String token = jwtService.generateToken(user);
        return AuthResponse.bearer(token, jwtService.getExpirationMs(), UserProfileResponse.from(user));
    }

    @Transactional(readOnly = true)
    public UserProfileResponse getCurrentUser(UUID userId) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User account not found"));

        if (user.getAccountStatus() != AccountStatus.ACTIVE) {
            throw new ForbiddenException("This account has been suspended");
        }

        return UserProfileResponse.from(user);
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
