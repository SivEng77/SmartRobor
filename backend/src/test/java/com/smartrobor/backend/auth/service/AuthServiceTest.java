package com.smartrobor.backend.auth.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.LoginRequest;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.UserProfileResponse;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ResourceNotFoundException;
import com.smartrobor.backend.common.exception.UnauthorizedException;
import com.smartrobor.backend.security.JwtService;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

@ExtendWith(MockitoExtension.class)
class AuthServiceTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private JwtService jwtService;

    private PasswordEncoder passwordEncoder;
    private AuthService authService;

    @BeforeEach
    void setUp() {
        passwordEncoder = new BCryptPasswordEncoder();
        authService = new AuthService(userRepository, passwordEncoder, jwtService);
    }

    @Test
    void registerNormalizesEmailAndDefaultsToEntrepreneurKhmer() {
        when(userRepository.existsByEmailIgnoreCase("visal@example.com")).thenReturn(false);
        stubSaveAndFlush();
        when(jwtService.generateToken(any(User.class))).thenReturn("jwt-token");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        AuthResponse response = authService.register(new RegisterRequest(
                "  Visal@Example.COM ",
                "StrongPass123",
                "  Chun Rattnakvisal  ",
                " 012345678 ",
                null,
                null
        ));

        assertThat(response.accessToken()).isEqualTo("jwt-token");
        assertThat(response.tokenType()).isEqualTo("Bearer");
        assertThat(response.user().email()).isEqualTo("visal@example.com");
        assertThat(response.user().fullName()).isEqualTo("Chun Rattnakvisal");
        assertThat(response.user().phone()).isEqualTo("012345678");
        assertThat(response.user().role()).isEqualTo(UserRole.ENTREPRENEUR);
        assertThat(response.user().languagePreference()).isEqualTo("km");
        assertThat(response.user().accountStatus()).isEqualTo(AccountStatus.ACTIVE);
    }

    @Test
    void registerPreservesProviderRoleAndEnglishPreference() {
        when(userRepository.existsByEmailIgnoreCase("supplier@example.com")).thenReturn(false);
        stubSaveAndFlush();
        when(jwtService.generateToken(any(User.class))).thenReturn("provider-token");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        AuthResponse response = authService.register(new RegisterRequest(
                "supplier@example.com",
                "SupplierPass123!",
                "Phnom Penh Coffee Supply",
                null,
                UserRole.PROVIDER,
                "en"
        ));

        assertThat(response.user().role()).isEqualTo(UserRole.PROVIDER);
        assertThat(response.user().languagePreference()).isEqualTo("en");
    }

    @Test
    void registerRejectsDuplicateAndCaseInsensitiveDuplicateEmail() {
        when(userRepository.existsByEmailIgnoreCase("taken@example.com")).thenReturn(true);

        assertThatThrownBy(() -> authService.register(new RegisterRequest(
                "TAKEN@example.com", "StrongPass123", "User", null, UserRole.ENTREPRENEUR, "en"
        ))).isInstanceOf(ConflictException.class);
    }

    @Test
    void registerTranslatesConcurrentDuplicateRaceToConflictException() {
        when(userRepository.existsByEmailIgnoreCase("race@example.com")).thenReturn(false);
        when(userRepository.saveAndFlush(any(User.class)))
                .thenThrow(new DataIntegrityViolationException("duplicate key value violates unique index"));

        assertThatThrownBy(() -> authService.register(new RegisterRequest(
                "race@example.com", "StrongPass123", "Race User", null, UserRole.ENTREPRENEUR, "km"
        ))).isInstanceOf(ConflictException.class)
                .hasMessageContaining("already exists");
    }

    @Test
    void registerRejectsSelfRegisteredAdmin() {
        when(userRepository.existsByEmailIgnoreCase("admin@example.com")).thenReturn(false);

        assertThatThrownBy(() -> authService.register(new RegisterRequest(
                "admin@example.com", "StrongPass123", "Admin", null, UserRole.ADMIN, "en"
        ))).isInstanceOf(ForbiddenException.class);
    }

    @Test
    void registerSupportsValidKhmerMixedUnicodeAndExact72BytePasswordsWithoutTrimming() {
        when(userRepository.existsByEmailIgnoreCase(any())).thenReturn(false);
        stubSaveAndFlush();
        when(jwtService.generateToken(any(User.class))).thenReturn("jwt-token");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        // 16 Khmer characters = 48 UTF-8 bytes
        String khmerPassword = "សួស្តីកម្ពុជា១២៣";
        // Mixed Khmer + ASCII + 4-byte emoji
        String mixedUnicodePassword = "សួស្តីPass123!😊";
        // Exactly 24 Khmer characters = 72 UTF-8 bytes
        String exact72ByteKhmer = "ក".repeat(24);
        assertThat(exact72ByteKhmer.getBytes(StandardCharsets.UTF_8)).hasSize(72);
        // Password with intentional leading and trailing spaces must NOT be trimmed
        String paddedPassword = "  Pass1234  ";

        authService.register(new RegisterRequest("km@example.com", khmerPassword, "Khmer User", null, null, "km"));
        authService.register(new RegisterRequest("mix@example.com", mixedUnicodePassword, "Mix User", null, null, "en"));
        authService.register(new RegisterRequest("exact@example.com", exact72ByteKhmer, "Exact User", null, null, "km"));
        authService.register(new RegisterRequest("pad@example.com", paddedPassword, "Pad User", null, null, "en"));

        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);
        verify(userRepository, org.mockito.Mockito.times(4)).saveAndFlush(captor.capture());

        User savedPaddedUser = captor.getAllValues().get(3);
        assertThat(passwordEncoder.matches(paddedPassword, savedPaddedUser.getPasswordHash())).isTrue();
        assertThat(passwordEncoder.matches("Pass1234", savedPaddedUser.getPasswordHash())).isFalse();
    }

    @Test
    void registerRejectsNullBlankShortAndOversizedUtf8PasswordsBeforeBcrypt() {
        // 25 Khmer characters = 75 UTF-8 bytes (exceeds BCrypt's 72-byte limit)
        String oversizedKhmer = "ក".repeat(25);
        String oversizedAscii = "a".repeat(73);
        String tooShortKhmer = "ក".repeat(7);

        for (String invalidPassword : new String[]{null, "", "        ", "short7!", tooShortKhmer, oversizedKhmer, oversizedAscii}) {
            assertThatThrownBy(() -> authService.register(new RegisterRequest(
                    "user@example.com", invalidPassword, "User", null, UserRole.ENTREPRENEUR, "km"
            ))).isInstanceOf(BadRequestException.class);
        }

        verify(userRepository, never()).saveAndFlush(any());
    }

    @Test
    void loginSucceedsForActiveUserWithKhmerPassword() {
        String khmerPassword = "សួស្តីកម្ពុជា១២៣";
        User user = buildActiveUser("owner@example.com", khmerPassword);
        when(userRepository.findByEmailIgnoreCase("owner@example.com")).thenReturn(Optional.of(user));
        when(jwtService.generateToken(user)).thenReturn("signed-jwt");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        AuthResponse response = authService.login(new LoginRequest("OWNER@example.com", khmerPassword));

        assertThat(response.accessToken()).isEqualTo("signed-jwt");
        assertThat(response.user().id()).isEqualTo(user.getId());
        assertThat(response.user().email()).isEqualTo("owner@example.com");
    }

    @Test
    void loginRejectsWrongPasswordUnknownEmailOversizedPasswordAndSuspendedAccount() {
        User suspended = buildActiveUser("owner@example.com", "CorrectPass123");
        suspended.setAccountStatus(AccountStatus.SUSPENDED);

        when(userRepository.findByEmailIgnoreCase("owner@example.com")).thenReturn(Optional.of(suspended));
        when(userRepository.findByEmailIgnoreCase("missing@example.com")).thenReturn(Optional.empty());

        // Unknown email -> 401
        assertThatThrownBy(() -> authService.login(new LoginRequest("missing@example.com", "AnyPass123")))
                .isInstanceOf(UnauthorizedException.class);

        // Wrong password on suspended account -> 401 (does not leak suspended status before password check)
        assertThatThrownBy(() -> authService.login(new LoginRequest("owner@example.com", "WrongPass")))
                .isInstanceOf(UnauthorizedException.class);

        // Oversized >72 UTF-8 byte password -> 401 before BCrypt (never 500)
        assertThatThrownBy(() -> authService.login(new LoginRequest("owner@example.com", "ក".repeat(25))))
                .isInstanceOf(UnauthorizedException.class);

        // Correct password on suspended account -> 403
        assertThatThrownBy(() -> authService.login(new LoginRequest("owner@example.com", "CorrectPass123")))
                .isInstanceOf(ForbiddenException.class);
    }

    @Test
    void getCurrentUserChecksLiveStatusAndExistence() {
        UUID activeId = UUID.randomUUID();
        User activeUser = buildActiveUser("active@example.com", "StrongPass123");
        activeUser.setId(activeId);

        UUID suspendedId = UUID.randomUUID();
        User suspendedUser = buildActiveUser("suspended@example.com", "StrongPass123");
        suspendedUser.setId(suspendedId);
        suspendedUser.setAccountStatus(AccountStatus.SUSPENDED);

        UUID deletedId = UUID.randomUUID();

        when(userRepository.findById(activeId)).thenReturn(Optional.of(activeUser));
        when(userRepository.findById(suspendedId)).thenReturn(Optional.of(suspendedUser));
        when(userRepository.findById(deletedId)).thenReturn(Optional.empty());

        UserProfileResponse profile = authService.getCurrentUser(activeId);
        assertThat(profile.id()).isEqualTo(activeId);
        assertThat(profile.email()).isEqualTo("active@example.com");

        assertThatThrownBy(() -> authService.getCurrentUser(suspendedId))
                .isInstanceOf(ForbiddenException.class);

        assertThatThrownBy(() -> authService.getCurrentUser(deletedId))
                .isInstanceOf(ResourceNotFoundException.class);
    }

    @Test
    void loginSupportsVerifiedPhoneOnlyAccountAndRejectsUnverifiedPhone() {
        User phoneOnlyUser = new User();
        phoneOnlyUser.setId(UUID.randomUUID());
        phoneOnlyUser.setEmail(null);
        phoneOnlyUser.setPhone("85512345678");
        phoneOnlyUser.setPhoneVerifiedAt(Instant.now());
        phoneOnlyUser.setPasswordHash(passwordEncoder.encode("StrongPass123"));
        phoneOnlyUser.setFullName("Phone Owner");
        phoneOnlyUser.setRole(UserRole.ENTREPRENEUR);
        phoneOnlyUser.setAccountStatus(AccountStatus.ACTIVE);
        phoneOnlyUser.setLanguagePreference("km");
        phoneOnlyUser.setCreatedAt(Instant.now());

        when(userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull("85512345678"))
                .thenReturn(Optional.of(phoneOnlyUser));
        when(userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull("855961234567"))
                .thenReturn(Optional.empty());
        when(userRepository.findById(phoneOnlyUser.getId())).thenReturn(Optional.of(phoneOnlyUser));
        when(jwtService.generateToken(phoneOnlyUser)).thenReturn("phone-jwt");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        AuthResponse response = authService.login(new LoginRequest(null, "012 345 678", "StrongPass123"));
        assertThat(response.accessToken()).isEqualTo("phone-jwt");
        assertThat(response.user().email()).isNull();
        assertThat(response.user().phone()).isEqualTo("85512345678");
        assertThat(response.user().phoneVerified()).isTrue();

        UserProfileResponse profile = authService.getCurrentUser(phoneOnlyUser.getId());
        assertThat(profile.email()).isNull();
        assertThat(profile.phoneVerified()).isTrue();

        // Unverified optional contact phone cannot authenticate.
        assertThatThrownBy(() -> authService.login(new LoginRequest(null, "096 123 4567", "StrongPass123")))
                .isInstanceOf(UnauthorizedException.class);
    }

    private User buildActiveUser(String email, String rawPassword) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail(email);
        user.setPasswordHash(passwordEncoder.encode(rawPassword));
        user.setFullName("Test User");
        user.setRole(UserRole.ENTREPRENEUR);
        user.setAccountStatus(AccountStatus.ACTIVE);
        user.setLanguagePreference("km");
        user.setCreatedAt(Instant.now());
        return user;
    }

    private void stubSaveAndFlush() {
        when(userRepository.saveAndFlush(any(User.class))).thenAnswer(invocation -> {
            User user = invocation.getArgument(0);
            user.setId(UUID.randomUUID());
            user.setCreatedAt(Instant.now());
            return user;
        });
    }
}
