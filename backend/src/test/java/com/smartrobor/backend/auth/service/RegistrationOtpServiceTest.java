package com.smartrobor.backend.auth.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.smartrobor.backend.auth.config.AuthOtpProperties;
import com.smartrobor.backend.auth.dto.AuthResponse;
import com.smartrobor.backend.auth.dto.RegisterOtpResponse;
import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.dto.ResendRegistrationOtpRequest;
import com.smartrobor.backend.auth.dto.VerifyRegistrationOtpRequest;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.RegistrationEmailOtp;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.RegistrationEmailOtpRepository;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ConflictException;
import com.smartrobor.backend.common.exception.ForbiddenException;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import com.smartrobor.backend.common.exception.TooManyRequestsException;
import com.smartrobor.backend.security.JwtService;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

@ExtendWith(MockitoExtension.class)
class RegistrationOtpServiceTest {

    private static final Instant START = Instant.parse("2026-12-31T09:00:00Z");

    @Mock
    private RegistrationEmailOtpRepository otpRepository;

    @Mock
    private UserRepository userRepository;

    @Mock
    private JwtService jwtService;

    @Mock
    private EmailOtpSender emailOtpSender;

    private PasswordEncoder passwordEncoder;
    private AuthOtpProperties otpProperties;
    private MutableClock clock;
    private RegistrationOtpService service;

    @BeforeEach
    void setUp() {
        passwordEncoder = new BCryptPasswordEncoder();
        otpProperties = new AuthOtpProperties();
        otpProperties.setExpirySeconds(180);
        otpProperties.setRegistrationLifetimeSeconds(900);
        otpProperties.setResendCooldownSeconds(30);
        otpProperties.setMaxAttempts(5);
        otpProperties.setRequireForDirectRegister(true);

        clock = new MutableClock(START);
        service = new RegistrationOtpService(
                otpRepository,
                userRepository,
                passwordEncoder,
                jwtService,
                emailOtpSender,
                otpProperties,
                clock
        );
    }

    @Test
    void requestOtpHashesPasswordAndOtpWithoutCreatingUser() {
        when(userRepository.existsByEmailIgnoreCase("visal@example.com")).thenReturn(false);
        when(otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc("visal@example.com"))
                .thenReturn(Optional.empty());
        when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> inv.getArgument(0));

        RegisterOtpResponse response = service.requestOtp(new RegisterRequest(
                "Visal@Example.COM",
                "StrongPass123",
                "  Chun Rattnakvisal ",
                " 012345678 ",
                null,
                null
        ));

        assertThat(response.registrationId()).isNotBlank();
        assertThat(response.email()).isEqualTo("visal@example.com");
        assertThat(response.expiresInSeconds()).isEqualTo(180);
        assertThat(response.resendCooldownSeconds()).isEqualTo(30);

        ArgumentCaptor<RegistrationEmailOtp> savedCaptor = ArgumentCaptor.forClass(RegistrationEmailOtp.class);
        verify(otpRepository).acquireEmailDispatchLock("visal@example.com");
        verify(otpRepository).saveAndFlush(savedCaptor.capture());
        RegistrationEmailOtp saved = savedCaptor.getValue();

        ArgumentCaptor<String> otpCaptor = ArgumentCaptor.forClass(String.class);
        verify(emailOtpSender).sendRegistrationOtp(
                eq("visal@example.com"),
                eq("Chun Rattnakvisal"),
                otpCaptor.capture(),
                eq("km"),
                eq(180)
        );

        String sentOtp = otpCaptor.getValue();
        assertThat(sentOtp).matches("^\\d{6}$");
        assertThat(saved.getRegistrationId()).isEqualTo(response.registrationId());
        assertThat(saved.getPasswordHash()).isNotEqualTo("StrongPass123");
        assertThat(passwordEncoder.matches("StrongPass123", saved.getPasswordHash())).isTrue();
        assertThat(saved.getOtpHash()).isNotEqualTo(sentOtp);
        assertThat(passwordEncoder.matches(sentOtp, saved.getOtpHash())).isTrue();
        assertThat(saved.getRole()).isEqualTo(UserRole.ENTREPRENEUR);
        assertThat(saved.getLanguagePreference()).isEqualTo("km");
        assertThat(saved.getPhone()).isEqualTo("012345678");
        assertThat(saved.getAttemptCount()).isZero();
        assertThat(saved.getExpiresAt()).isEqualTo(START.plusSeconds(180));
        assertThat(saved.getRegistrationExpiresAt()).isEqualTo(START.plusSeconds(900));
        verify(userRepository, never()).saveAndFlush(any());
    }

    @Test
    void twoConcurrentSignupsForSameEmailCannotConfirmEachOthersCredentials() {
        Map<String, RegistrationEmailOtp> store = new HashMap<>();
        AtomicReference<String> lastOtp = new AtomicReference<>();

        lenient().when(userRepository.existsByEmailIgnoreCase("shared@example.com")).thenReturn(false);
        lenient().when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> {
            RegistrationEmailOtp row = inv.getArgument(0);
            store.put(row.getRegistrationId(), row);
            return row;
        });
        lenient().when(otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc("shared@example.com"))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getEmail().equalsIgnoreCase("shared@example.com"))
                        .max(Comparator.comparing(RegistrationEmailOtp::getLastSentAt)));
        lenient().when(otpRepository.findByRegistrationIdAndEmailForUpdate(anyString(), eq("shared@example.com")))
                .thenAnswer(inv -> {
                    String regId = inv.getArgument(0);
                    return Optional.ofNullable(store.get(regId));
                });
        doAnswer(inv -> {
            store.values().removeIf(o -> o.getEmail().equalsIgnoreCase(inv.getArgument(0)));
            return null;
        }).when(otpRepository).deleteByEmailIgnoreCase(anyString());
        doAnswer(inv -> {
            lastOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(emailOtpSender).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        when(userRepository.saveAndFlush(any(User.class))).thenAnswer(inv -> {
            User user = inv.getArgument(0);
            user.setId(UUID.randomUUID());
            user.setCreatedAt(clock.instant());
            return user;
        });
        when(jwtService.generateToken(any(User.class))).thenReturn("jwt-a");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        // Screen A requests OTP
        RegisterOtpResponse respA = service.requestOtp(new RegisterRequest(
                "shared@example.com", "PasswordA123", "Owner A", null, UserRole.ENTREPRENEUR, "km"
        ));
        String otpA = lastOtp.get();

        // Screen B requests OTP with different credentials.
        clock.advanceSeconds(35);
        RegisterOtpResponse respB = service.requestOtp(new RegisterRequest(
                "shared@example.com", "PasswordB999", "Attacker B", null, UserRole.PROVIDER, "en"
        ));
        String otpB = lastOtp.get();

        assertThat(respB.registrationId()).isNotEqualTo(respA.registrationId());
        assertThat(store).hasSize(2);

        // Cross-attempt OTP verification must fail.
        if (!otpA.equals(otpB)) {
            assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                    respA.registrationId(), "shared@example.com", otpB
            ))).isInstanceOf(BadRequestException.class);
            assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                    respB.registrationId(), "shared@example.com", otpA
            ))).isInstanceOf(BadRequestException.class);
        }

        // Screen A verifies and activates Owner A.
        AuthResponse verified = service.verifyOtp(new VerifyRegistrationOtpRequest(
                respA.registrationId(), "shared@example.com", otpA
        ));
        ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);
        verify(userRepository).saveAndFlush(userCaptor.capture());
        User created = userCaptor.getValue();

        assertThat(verified.accessToken()).isEqualTo("jwt-a");
        assertThat(created.getFullName()).isEqualTo("Owner A");
        assertThat(created.getRole()).isEqualTo(UserRole.ENTREPRENEUR);
        assertThat(passwordEncoder.matches("PasswordA123", created.getPasswordHash())).isTrue();
        assertThat(passwordEncoder.matches("PasswordB999", created.getPasswordHash())).isFalse();
        assertThat(store).isEmpty();
    }

    @Test
    void absoluteRegistrationLifetimeCapsResendExpiryAndRejectsAbandonedCredentials() {
        AtomicReference<String> lastOtp = new AtomicReference<>();
        RegistrationEmailOtp pending = buildPending(
                "reg-life-1",
                "life@example.com",
                "123456",
                START,
                START.plusSeconds(180),
                START.plusSeconds(900)
        );
        when(userRepository.existsByEmailIgnoreCase("life@example.com")).thenReturn(false);
        when(otpRepository.findByRegistrationIdAndEmailForUpdate("reg-life-1", "life@example.com"))
                .thenReturn(Optional.of(pending));
        lenient().when(otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc("life@example.com"))
                .thenReturn(Optional.of(pending));
        when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> inv.getArgument(0));
        doAnswer(inv -> {
            lastOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(emailOtpSender).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        // t+200s: OTP expired, signup still active -> resend works.
        clock.set(START.plusSeconds(200));
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-life-1", "life@example.com", "123456"
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Verification code has expired");

        RegisterOtpResponse resent1 = service.resendOtp(new ResendRegistrationOtpRequest(
                "reg-life-1", "life@example.com"
        ));
        assertThat(resent1.expiresInSeconds()).isEqualTo(180);

        // t+850s: OTP expiry capped to remaining 50s.
        clock.set(START.plusSeconds(850));
        RegisterOtpResponse resent2 = service.resendOtp(new ResendRegistrationOtpRequest(
                "reg-life-1", "life@example.com"
        ));
        assertThat(resent2.expiresInSeconds()).isEqualTo(50);
        assertThat(pending.getExpiresAt()).isEqualTo(START.plusSeconds(900));
        String latestOtp = lastOtp.get();

        // t+901s: signup expired -> resend/verify reject and delete.
        clock.set(START.plusSeconds(901));
        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest(
                "reg-life-1", "life@example.com"
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Pending registration has expired");
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-life-1", "life@example.com", latestOtp
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Pending registration has expired");

        verify(otpRepository, org.mockito.Mockito.times(2)).delete(pending);
        verify(otpRepository, org.mockito.Mockito.atLeast(3)).acquireEmailDispatchLock("life@example.com");

        when(otpRepository.deleteExpiredOutsideCooldown(
                START.plusSeconds(901),
                START.plusSeconds(901 - 30)
        )).thenReturn(3);
        assertThat(service.purgeExpiredRegistrations()).isEqualTo(3);
    }

    @Test
    void resendJustBeforeRegistrationExpiryKeepsCooldownForNewRequest() {
        Map<String, RegistrationEmailOtp> store = new HashMap<>();
        lenient().when(userRepository.existsByEmailIgnoreCase("edge@example.com")).thenReturn(false);
        lenient().when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> {
            RegistrationEmailOtp row = inv.getArgument(0);
            store.put(row.getRegistrationId(), row);
            return row;
        });
        lenient().when(otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc("edge@example.com"))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getEmail().equalsIgnoreCase("edge@example.com"))
                        .max(Comparator.comparing(RegistrationEmailOtp::getLastSentAt)));
        lenient().when(otpRepository.findByRegistrationIdAndEmailForUpdate(anyString(), eq("edge@example.com")))
                .thenAnswer(inv -> Optional.ofNullable(store.get(inv.getArgument(0))));
        lenient().when(otpRepository.deleteExpiredOutsideCooldown(any(Instant.class), any(Instant.class)))
                .thenAnswer(inv -> {
                    Instant regCutoff = inv.getArgument(0);
                    Instant cooldownCutoff = inv.getArgument(1);
                    int before = store.size();
                    store.values().removeIf(o ->
                            !o.getRegistrationExpiresAt().isAfter(regCutoff)
                                    && !o.getLastSentAt().isAfter(cooldownCutoff));
                    return before - store.size();
                });

        RegisterOtpResponse first = service.requestOtp(new RegisterRequest(
                "edge@example.com", "StrongPass123", "Edge User", null, UserRole.ENTREPRENEUR, "km"
        ));

        // t=890s: 10s before registration expiry.
        clock.set(START.plusSeconds(890));
        RegisterOtpResponse resent = service.resendOtp(new ResendRegistrationOtpRequest(
                first.registrationId(), "edge@example.com"
        ));
        assertThat(resent.expiresInSeconds()).isEqualTo(10);

        // t=901s: expired, but 30s cooldown still blocks.
        clock.set(START.plusSeconds(901));
        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "edge@example.com", "NewStrongPass123", "Edge User", null, UserRole.ENTREPRENEUR, "km"
        ))).isInstanceOf(TooManyRequestsException.class);
        assertThat(store).hasSize(1);

        // t=920s: cooldown ended -> purge and allow signup.
        clock.set(START.plusSeconds(920));
        RegisterOtpResponse next = service.requestOtp(new RegisterRequest(
                "edge@example.com", "NewStrongPass123", "Edge User", null, UserRole.ENTREPRENEUR, "km"
        ));
        assertThat(next.registrationId()).isNotEqualTo(first.registrationId());
        assertThat(store).hasSize(1).containsKey(next.registrationId());
    }

    @Test
    void resendOtpRespectsPerEmailCooldownTriggeredByAnotherRegistration() {
        RegistrationEmailOtp regA = buildPending(
                "reg-a",
                "shared@example.com",
                "123456",
                START.minusSeconds(60),
                START.plusSeconds(120),
                START.plusSeconds(840)
        );
        RegistrationEmailOtp regB = buildPending(
                "reg-b",
                "shared@example.com",
                "654321",
                START.minusSeconds(10),
                START.plusSeconds(170),
                START.plusSeconds(890)
        );

        when(userRepository.existsByEmailIgnoreCase("shared@example.com")).thenReturn(false);
        when(otpRepository.findByRegistrationIdAndEmailForUpdate("reg-a", "shared@example.com"))
                .thenReturn(Optional.of(regA));
        when(otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc("shared@example.com"))
                .thenReturn(Optional.of(regB));

        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest("reg-a", "shared@example.com")))
                .isInstanceOf(TooManyRequestsException.class);

        verify(otpRepository).acquireEmailDispatchLock("shared@example.com");
        verify(emailOtpSender, never()).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void requestOtpRejectsDuplicateUserAdminAndInvalidPasswords() {
        when(userRepository.existsByEmailIgnoreCase("taken@example.com")).thenReturn(true);

        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "TAKEN@example.com", "StrongPass123", "User", null, UserRole.ENTREPRENEUR, "en"
        ))).isInstanceOf(ConflictException.class);

        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "admin@example.com", "StrongPass123", "Admin", null, UserRole.ADMIN, "en"
        ))).isInstanceOf(ForbiddenException.class);

        // 25 Khmer chars = 75 bytes (> 72B limit).
        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "km@example.com", "ក".repeat(25), "Khmer", null, UserRole.ENTREPRENEUR, "km"
        ))).isInstanceOf(BadRequestException.class);

        verify(emailOtpSender, never()).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void requestOtpAndResendEnforceCooldown() {
        RegistrationEmailOtp pending = buildPending(
                "reg-cd-1",
                "cooldown@example.com",
                "123456",
                START.minusSeconds(10),
                START.plusSeconds(170),
                START.plusSeconds(890)
        );
        when(userRepository.existsByEmailIgnoreCase("cooldown@example.com")).thenReturn(false);
        when(otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc("cooldown@example.com"))
                .thenReturn(Optional.of(pending));
        when(otpRepository.findByRegistrationIdAndEmailForUpdate("reg-cd-1", "cooldown@example.com"))
                .thenReturn(Optional.of(pending));

        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "cooldown@example.com", "StrongPass123", "User", null, UserRole.ENTREPRENEUR, "en"
        ))).isInstanceOf(TooManyRequestsException.class);

        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest(
                "reg-cd-1", "cooldown@example.com"
        ))).isInstanceOf(TooManyRequestsException.class);

        verify(emailOtpSender, never()).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void requestOtpPropagatesMailFailureAsServiceUnavailable() {
        when(userRepository.existsByEmailIgnoreCase("fail@example.com")).thenReturn(false);
        when(otpRepository.findTopByEmailIgnoreCaseOrderByLastSentAtDesc("fail@example.com"))
                .thenReturn(Optional.empty());
        when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> inv.getArgument(0));
        doThrow(new ServiceUnavailableException("SMTP down"))
                .when(emailOtpSender).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "fail@example.com", "StrongPass123", "Fail User", null, UserRole.ENTREPRENEUR, "en"
        ))).isInstanceOf(ServiceUnavailableException.class);
    }

    @Test
    void verifyOtpCreatesActiveUserWithoutDoubleHashingAndDeletesPendingRowsForEmail() {
        RegistrationEmailOtp pending = buildPending(
                "reg-ok-1",
                "ok@example.com",
                "654321",
                START.minusSeconds(40),
                START.plusSeconds(140),
                START.plusSeconds(860)
        );
        when(otpRepository.findByRegistrationIdAndEmailForUpdate("reg-ok-1", "ok@example.com"))
                .thenReturn(Optional.of(pending));
        when(userRepository.existsByEmailIgnoreCase("ok@example.com")).thenReturn(false);
        when(userRepository.saveAndFlush(any(User.class))).thenAnswer(inv -> {
            User user = inv.getArgument(0);
            user.setId(UUID.randomUUID());
            user.setCreatedAt(START);
            return user;
        });
        when(jwtService.generateToken(any(User.class))).thenReturn("issued-jwt");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        AuthResponse response = service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-ok-1", "OK@example.com", "654321"
        ));

        ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);
        verify(userRepository).saveAndFlush(userCaptor.capture());
        User createdUser = userCaptor.getValue();

        assertThat(createdUser.getEmail()).isEqualTo("ok@example.com");
        assertThat(createdUser.getAccountStatus()).isEqualTo(AccountStatus.ACTIVE);
        assertThat(createdUser.getPasswordHash()).isEqualTo(pending.getPasswordHash());
        assertThat(passwordEncoder.matches("StrongPass123", createdUser.getPasswordHash())).isTrue();
        assertThat(response.accessToken()).isEqualTo("issued-jwt");
        assertThat(response.user().email()).isEqualTo("ok@example.com");
        verify(otpRepository).deleteByEmailIgnoreCase("ok@example.com");
        verify(otpRepository).flush();
    }

    @Test
    void verifyOtpIncrementsAttemptsAndBlocksExpiredOrExhaustedCodes() {
        RegistrationEmailOtp wrongPending = buildPending(
                "reg-wrong-1",
                "wrong@example.com",
                "123456",
                START.minusSeconds(40),
                START.plusSeconds(140),
                START.plusSeconds(860)
        );
        when(otpRepository.findByRegistrationIdAndEmailForUpdate("reg-wrong-1", "wrong@example.com"))
                .thenReturn(Optional.of(wrongPending));

        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-wrong-1", "wrong@example.com", "000000"
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("Invalid verification code");
        assertThat(wrongPending.getAttemptCount()).isEqualTo(1);
        verify(otpRepository).saveAndFlush(wrongPending);

        RegistrationEmailOtp expiredPending = buildPending(
                "reg-exp-1",
                "expired@example.com",
                "123456",
                START.minusSeconds(300),
                START.minusSeconds(1),
                START.plusSeconds(600)
        );
        when(otpRepository.findByRegistrationIdAndEmailForUpdate("reg-exp-1", "expired@example.com"))
                .thenReturn(Optional.of(expiredPending));
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-exp-1", "expired@example.com", "123456"
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("expired");

        RegistrationEmailOtp lockedPending = buildPending(
                "reg-lock-1",
                "locked@example.com",
                "123456",
                START.minusSeconds(40),
                START.plusSeconds(140),
                START.plusSeconds(860)
        );
        lockedPending.setAttemptCount(5);
        when(otpRepository.findByRegistrationIdAndEmailForUpdate("reg-lock-1", "locked@example.com"))
                .thenReturn(Optional.of(lockedPending));
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-lock-1", "locked@example.com", "123456"
        ))).isInstanceOf(TooManyRequestsException.class);
    }

    @Test
    void authServiceBlocksDirectRegisterWhenOtpRequired() {
        AuthOtpProperties enforcingProps = new AuthOtpProperties();
        enforcingProps.setRequireForDirectRegister(true);
        AuthService authService = new AuthService(userRepository, passwordEncoder, jwtService, enforcingProps);

        assertThatThrownBy(() -> authService.register(new RegisterRequest(
                "direct@example.com", "StrongPass123", "Direct User", null, UserRole.ENTREPRENEUR, "km"
        ))).isInstanceOf(BadRequestException.class)
                .hasMessageContaining("request-otp");

        verify(userRepository, never()).saveAndFlush(any());
    }

    private RegistrationEmailOtp buildPending(
            String registrationId,
            String email,
            String rawOtp,
            Instant lastSentAt,
            Instant expiresAt,
            Instant registrationExpiresAt
    ) {
        RegistrationEmailOtp pending = new RegistrationEmailOtp();
        pending.setId(UUID.randomUUID());
        pending.setRegistrationId(registrationId);
        pending.setEmail(email);
        pending.setFullName("Sokha Chan");
        pending.setPhone("012345678");
        pending.setPasswordHash(passwordEncoder.encode("StrongPass123"));
        pending.setOtpHash(passwordEncoder.encode(rawOtp));
        pending.setRole(UserRole.ENTREPRENEUR);
        pending.setLanguagePreference("km");
        pending.setAttemptCount(0);
        pending.setMaxAttempts(5);
        pending.setResendCount(0);
        pending.setLastSentAt(lastSentAt);
        pending.setExpiresAt(expiresAt);
        pending.setRegistrationExpiresAt(registrationExpiresAt);
        pending.setCreatedAt(lastSentAt);
        pending.setUpdatedAt(lastSentAt);
        return pending;
    }

    private static final class MutableClock extends Clock {
        private Instant current;

        private MutableClock(Instant initial) {
            this.current = initial;
        }

        private void advanceSeconds(long seconds) {
            this.current = this.current.plusSeconds(seconds);
        }

        private void set(Instant instant) {
            this.current = instant;
        }

        @Override
        public ZoneId getZone() {
            return ZoneOffset.UTC;
        }

        @Override
        public Clock withZone(ZoneId zone) {
            return this;
        }

        @Override
        public Instant instant() {
            return current;
        }
    }
}
