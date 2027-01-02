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
import com.smartrobor.backend.auth.model.OtpChannel;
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

    @Mock
    private SmsOtpSender smsOtpSender;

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
                smsOtpSender,
                otpProperties,
                clock
        );
    }

    @Test
    void requestOtpHashesPasswordAndOtpWithoutCreatingUser() {
        when(userRepository.existsByEmailIgnoreCase("visal@example.com")).thenReturn(false);
        when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("visal@example.com", OtpChannel.EMAIL))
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
        lenient().when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("shared@example.com", OtpChannel.EMAIL))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getOtpChannel() == OtpChannel.EMAIL && "shared@example.com".equalsIgnoreCase(o.getEmail()))
                        .max(Comparator.comparing(RegistrationEmailOtp::getLastSentAt)));
        lenient().when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate(anyString(), eq("shared@example.com"), eq(OtpChannel.EMAIL)))
                .thenAnswer(inv -> {
                    String regId = inv.getArgument(0);
                    RegistrationEmailOtp row = store.get(regId);
                    return row != null && row.getOtpChannel() == OtpChannel.EMAIL ? Optional.of(row) : Optional.empty();
                });
        doAnswer(inv -> {
            String email = inv.getArgument(0);
            OtpChannel ch = inv.getArgument(1);
            store.values().removeIf(o -> o.getOtpChannel() == ch && email.equalsIgnoreCase(o.getEmail()));
            return null;
        }).when(otpRepository).deleteByEmailIgnoreCaseAndOtpChannel(anyString(), any(OtpChannel.class));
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
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-life-1", "life@example.com", OtpChannel.EMAIL))
                .thenReturn(Optional.of(pending));
        lenient().when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("life@example.com", OtpChannel.EMAIL))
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
        lenient().when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("edge@example.com", OtpChannel.EMAIL))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getOtpChannel() == OtpChannel.EMAIL && "edge@example.com".equalsIgnoreCase(o.getEmail()))
                        .max(Comparator.comparing(RegistrationEmailOtp::getLastSentAt)));
        lenient().when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate(anyString(), eq("edge@example.com"), eq(OtpChannel.EMAIL)))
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
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-a", "shared@example.com", OtpChannel.EMAIL))
                .thenReturn(Optional.of(regA));
        when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("shared@example.com", OtpChannel.EMAIL))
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
        when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("cooldown@example.com", OtpChannel.EMAIL))
                .thenReturn(Optional.of(pending));
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-cd-1", "cooldown@example.com", OtpChannel.EMAIL))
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
        when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("fail@example.com", OtpChannel.EMAIL))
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
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-ok-1", "ok@example.com", OtpChannel.EMAIL))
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
        verify(otpRepository).deleteByEmailIgnoreCaseAndOtpChannel("ok@example.com", OtpChannel.EMAIL);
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
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-wrong-1", "wrong@example.com", OtpChannel.EMAIL))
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
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-exp-1", "expired@example.com", OtpChannel.EMAIL))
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
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-lock-1", "locked@example.com", OtpChannel.EMAIL))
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

    @Test
    void requestOtpRejectsMixedEmailAndPhoneOnSmsChannelWithoutDispatchingSms() {
        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "unverified@example.com",
                "StrongPass123",
                "Mixed User",
                "+855 12 345 678",
                UserRole.ENTREPRENEUR,
                "km",
                OtpChannel.SMS
        )))
                .isInstanceOf(BadRequestException.class)
                .satisfies(ex -> assertThat(((BadRequestException) ex).getFieldErrors()).containsKey("email"));

        verify(otpRepository, never()).acquireEmailDispatchLock(anyString());
        verify(otpRepository, never()).acquirePhoneDispatchLock(anyString());
        verify(otpRepository, never()).saveAndFlush(any());
        verify(smsOtpSender, never()).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
        verify(emailOtpSender, never()).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void phoneOnlyRegistrationLifecycleVerifiesPhoneWithoutEmailAndEnforcesCooldownAndErrors() {
        AtomicReference<String> sentOtp = new AtomicReference<>();
        Map<String, RegistrationEmailOtp> store = new HashMap<>();

        when(userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull("85512345678")).thenReturn(false);
        when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> {
            RegistrationEmailOtp row = inv.getArgument(0);
            store.put(row.getRegistrationId(), row);
            return row;
        });
        when(otpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc("85512345678", OtpChannel.SMS)).thenAnswer(inv ->
                store.values().stream()
                        .filter(r -> r.getOtpChannel() == OtpChannel.SMS && "85512345678".equals(r.getPhone()))
                        .max(Comparator.comparing(RegistrationEmailOtp::getLastSentAt)));
        when(otpRepository.findByRegistrationIdAndPhoneAndOtpChannelForUpdate(anyString(), eq("85512345678"), eq(OtpChannel.SMS)))
                .thenAnswer(inv -> {
                    RegistrationEmailOtp row = store.get(inv.getArgument(0));
                    return row != null && row.getOtpChannel() == OtpChannel.SMS ? Optional.of(row) : Optional.empty();
                });
        doAnswer(inv -> {
            sentOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(smsOtpSender).sendRegistrationOtp(eq("85512345678"), anyString(), anyString(), eq("km"), anyInt());
        when(userRepository.saveAndFlush(any(User.class))).thenAnswer(inv -> {
            User user = inv.getArgument(0);
            user.setId(UUID.randomUUID());
            user.setCreatedAt(clock.instant());
            return user;
        });
        when(jwtService.generateToken(any(User.class))).thenReturn("phone-only-jwt");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        RegisterOtpResponse requested = service.requestOtp(new RegisterRequest(
                null, "StrongPass123", "Sokha SMS", "012 345 678", UserRole.ENTREPRENEUR, "km", null
        ));
        assertThat(requested.channel()).isEqualTo(OtpChannel.SMS);
        assertThat(requested.email()).isNull();
        assertThat(requested.phone()).isEqualTo("85512345678");

        // Resend cooldown enforced.
        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest(
                requested.registrationId(), null, "012 345 678"
        ))).isInstanceOf(TooManyRequestsException.class);

        // Wrong code increments attempts without creating user.
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                requested.registrationId(), null, "85512345678", "000000"
        ))).isInstanceOf(BadRequestException.class);
        assertThat(store.get(requested.registrationId()).getAttemptCount()).isEqualTo(1);
        verify(userRepository, never()).saveAndFlush(any());

        // Valid OTP activates phone-only account with phoneVerifiedAt set and email null.
        AuthResponse verified = service.verifyOtp(new VerifyRegistrationOtpRequest(
                requested.registrationId(), null, "+855 12 345 678", sentOtp.get()
        ));
        assertThat(verified.accessToken()).isEqualTo("phone-only-jwt");
        assertThat(verified.user().email()).isNull();
        assertThat(verified.user().phone()).isEqualTo("85512345678");
        assertThat(verified.user().phoneVerified()).isTrue();
        verify(otpRepository).deleteByPhoneAndOtpChannel("85512345678", OtpChannel.SMS);
        verify(otpRepository, never()).deleteByEmailIgnoreCaseAndOtpChannel(anyString(), any(OtpChannel.class));
    }

    @Test
    void legacyMixedContactPendingSmsRowCannotResendOrActivateUnverifiedEmail() {
        RegistrationEmailOtp legacyCooldown = buildPending(
                "reg-legacy-cd", "unverified@example.com", "654321",
                START.minusSeconds(10), START.plusSeconds(170), START.plusSeconds(890)
        );
        legacyCooldown.setPhone("85512345678");
        legacyCooldown.setOtpChannel(OtpChannel.SMS);

        when(userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull("85512345678")).thenReturn(false);
        when(userRepository.existsByEmailIgnoreCase("unverified@example.com")).thenReturn(false);
        when(otpRepository.findByRegistrationIdAndPhoneAndOtpChannelForUpdate("reg-legacy-cd", "85512345678", OtpChannel.SMS))
                .thenReturn(Optional.of(legacyCooldown));
        // Channel-scoped email lookup cannot even match a legacy SMS row.
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-legacy-cd", "unverified@example.com", OtpChannel.EMAIL))
                .thenReturn(Optional.empty());

        // Inside cooldown: reject on both phone and email paths without deleting row or sending OTP.
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-legacy-cd", null, "85512345678", "654321"
        ))).isInstanceOf(BadRequestException.class);
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-legacy-cd", "unverified@example.com", "654321"
        ))).isInstanceOf(BadRequestException.class);
        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest(
                "reg-legacy-cd", null, "85512345678"
        ))).isInstanceOf(BadRequestException.class);
        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest(
                "reg-legacy-cd", "unverified@example.com"
        ))).isInstanceOf(BadRequestException.class);
        verify(otpRepository, never()).delete(legacyCooldown);

        // Outside cooldown: reject and purge legacy row cleanly without activating account or dispatching.
        clock.set(START.plusSeconds(60));
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-legacy-cd", null, "85512345678", "654321"
        ))).isInstanceOf(BadRequestException.class);
        verify(otpRepository).delete(legacyCooldown);
        verify(userRepository, never()).saveAndFlush(any());
        verify(smsOtpSender, never()).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
        verify(emailOtpSender, never()).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void emailRegistrationWithOptionalPhoneKeepsPhoneUnverifiedAndIsolatesChannels() {
        RegistrationEmailOtp pendingEmail = buildPending(
                "reg-email-opt", "owner@example.com", "654321",
                START.minusSeconds(40), START.plusSeconds(140), START.plusSeconds(860)
        );
        pendingEmail.setOtpChannel(OtpChannel.EMAIL);
        pendingEmail.setPhone("85512345678");

        when(otpRepository.findByRegistrationIdAndPhoneAndOtpChannelForUpdate("reg-email-opt", "85512345678", OtpChannel.SMS))
                .thenReturn(Optional.empty());
        when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate("reg-email-opt", "owner@example.com", OtpChannel.EMAIL))
                .thenReturn(Optional.of(pendingEmail));
        when(userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull("85512345678")).thenReturn(false);
        when(userRepository.existsByEmailIgnoreCase("owner@example.com")).thenReturn(false);
        when(userRepository.saveAndFlush(any(User.class))).thenAnswer(inv -> {
            User user = inv.getArgument(0);
            user.setId(UUID.randomUUID());
            user.setCreatedAt(START);
            return user;
        });
        when(jwtService.generateToken(any(User.class))).thenReturn("email-jwt");
        when(jwtService.getExpirationMs()).thenReturn(86_400_000L);

        // Phone-addressed resend/verify must not operate on an EMAIL registration.
        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest(
                "reg-email-opt", null, "012345678"
        ))).isInstanceOf(BadRequestException.class);
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-email-opt", null, "012345678", "654321"
        ))).isInstanceOf(BadRequestException.class);

        AuthResponse verified = service.verifyOtp(new VerifyRegistrationOtpRequest(
                "reg-email-opt", "owner@example.com", "654321"
        ));
        ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);
        verify(userRepository).saveAndFlush(userCaptor.capture());
        assertThat(userCaptor.getValue().getEmail()).isEqualTo("owner@example.com");
        assertThat(userCaptor.getValue().getPhone()).isEqualTo("85512345678");
        assertThat(userCaptor.getValue().getPhoneVerifiedAt()).isNull();
        assertThat(verified.user().phoneVerified()).isFalse();
    }

    @Test
    void smsGatewayFailurePropagatesWithoutRetrySoTransactionRollsBack() {
        when(userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull("85512345678")).thenReturn(false);
        when(otpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc("85512345678", OtpChannel.SMS))
                .thenReturn(Optional.empty());
        when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> inv.getArgument(0));
        doThrow(new ServiceUnavailableException("Unable to send verification SMS right now. Please try again."))
                .when(smsOtpSender).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                null, "StrongPass123", "SMS Fail", "012345678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ))).isInstanceOf(ServiceUnavailableException.class);

        // Single attempt only so failed/ambiguous gateway calls cannot spend duplicate credits.
        verify(smsOtpSender, org.mockito.Mockito.times(1))
                .sendRegistrationOtp(eq("85512345678"), eq("SMS Fail"), anyString(), eq("km"), anyInt());
    }

    @Test
    void scenarioA_emailPendingWithOptionalPhoneDoesNotBlockOrGetDeletedBySmsRegistration() {
        Map<String, RegistrationEmailOtp> store = new HashMap<>();
        AtomicReference<String> lastEmailOtp = new AtomicReference<>();
        AtomicReference<String> lastSmsOtp = new AtomicReference<>();
        wireChannelAwareStore(store, lastEmailOtp, lastSmsOtp);

        // 1. EMAIL registration holds optional unverified contact phone 85512345678.
        RegisterOtpResponse emailReq = service.requestOtp(new RegisterRequest(
                "email.a@example.com", "EmailPass123", "Email A", "85512345678", UserRole.ENTREPRENEUR, "en", OtpChannel.EMAIL
        ));
        String emailOtp = lastEmailOtp.get();

        // 2. Immediately (0s elapsed, inside EMAIL cooldown), SMS registration on same phone succeeds.
        RegisterOtpResponse smsReq = service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS A", "012 345 678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ));
        String smsOtp = lastSmsOtp.get();
        assertThat(store).hasSize(2);

        // 3. Verifying SMS creates phone-only account and preserves pending EMAIL row.
        AuthResponse smsAuth = service.verifyOtp(new VerifyRegistrationOtpRequest(
                smsReq.registrationId(), null, "85512345678", smsOtp
        ));
        assertThat(smsAuth.user().email()).isNull();
        assertThat(smsAuth.user().phoneVerified()).isTrue();
        assertThat(store).containsOnlyKeys(emailReq.registrationId());

        // 4. Original EMAIL registration still completes with optional phone kept unverified.
        AuthResponse emailAuth = service.verifyOtp(new VerifyRegistrationOtpRequest(
                emailReq.registrationId(), "email.a@example.com", emailOtp
        ));
        assertThat(emailAuth.user().email()).isEqualTo("email.a@example.com");
        assertThat(emailAuth.user().phone()).isEqualTo("85512345678");
        assertThat(emailAuth.user().phoneVerified()).isFalse();
        assertThat(store).isEmpty();
    }

    @Test
    void scenarioB_smsPendingFirstSurvivesEmailVerificationWithSameOptionalPhone() {
        Map<String, RegistrationEmailOtp> store = new HashMap<>();
        AtomicReference<String> lastEmailOtp = new AtomicReference<>();
        AtomicReference<String> lastSmsOtp = new AtomicReference<>();
        wireChannelAwareStore(store, lastEmailOtp, lastSmsOtp);

        // 1. SMS registration pending first.
        RegisterOtpResponse smsReq = service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS B", "+855 12 345 678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ));
        String smsOtp = lastSmsOtp.get();

        // 2. Immediately (0s elapsed, inside SMS cooldown), EMAIL registration with same optional phone succeeds.
        RegisterOtpResponse emailReq = service.requestOtp(new RegisterRequest(
                "email.b@example.com", "EmailPass123", "Email B", "85512345678", UserRole.ENTREPRENEUR, "en", OtpChannel.EMAIL
        ));
        String emailOtp = lastEmailOtp.get();
        assertThat(store).hasSize(2);

        // 3. Completing EMAIL leaves pending SMS row untouched.
        AuthResponse emailAuth = service.verifyOtp(new VerifyRegistrationOtpRequest(
                emailReq.registrationId(), "email.b@example.com", emailOtp
        ));
        assertThat(emailAuth.user().phoneVerified()).isFalse();
        assertThat(store).containsOnlyKeys(smsReq.registrationId());

        // 4. Original SMS registration still completes as verified phone-only account.
        AuthResponse smsAuth = service.verifyOtp(new VerifyRegistrationOtpRequest(
                smsReq.registrationId(), null, "012345678", smsOtp
        ));
        assertThat(smsAuth.user().email()).isNull();
        assertThat(smsAuth.user().phoneVerified()).isTrue();
        assertThat(store).isEmpty();
    }

    @Test
    void scenarioC_sameChannelCooldownEnforcedAcrossCambodianPhoneFormatsAndEmailCase() {
        Map<String, RegistrationEmailOtp> store = new HashMap<>();
        wireChannelAwareStore(store, new AtomicReference<>(), new AtomicReference<>());

        service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS C", "012 345 678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ));
        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS C", "+855-12-345-678", UserRole.ENTREPRENEUR, "en", OtpChannel.SMS
        ))).isInstanceOf(TooManyRequestsException.class);
        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS C", "85512345678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ))).isInstanceOf(TooManyRequestsException.class);

        service.requestOtp(new RegisterRequest(
                "Same@Example.com", "EmailPass123", "Email C", null, UserRole.ENTREPRENEUR, "en", OtpChannel.EMAIL
        ));
        assertThatThrownBy(() -> service.requestOtp(new RegisterRequest(
                "same@example.com", "EmailPass123", "Email C", null, UserRole.ENTREPRENEUR, "en", OtpChannel.EMAIL
        ))).isInstanceOf(TooManyRequestsException.class);
    }

    @Test
    void scenarioD_resendIsolationPreservesOtherChannelCooldownAndOtp() {
        Map<String, RegistrationEmailOtp> store = new HashMap<>();
        AtomicReference<String> lastEmailOtp = new AtomicReference<>();
        AtomicReference<String> lastSmsOtp = new AtomicReference<>();
        wireChannelAwareStore(store, lastEmailOtp, lastSmsOtp);

        RegisterOtpResponse emailReq = service.requestOtp(new RegisterRequest(
                "resend@example.com", "EmailPass123", "Email D", "85512345678", UserRole.ENTREPRENEUR, "en", OtpChannel.EMAIL
        ));
        RegisterOtpResponse smsReq = service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS D", "012 345 678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ));
        String originalSmsOtp = lastSmsOtp.get();
        String originalEmailOtp = lastEmailOtp.get();
        String originalSmsHash = store.get(smsReq.registrationId()).getOtpHash();

        // Advance past cooldown: resend EMAIL must not update SMS OTP hash or trigger SMS cooldown.
        clock.advanceSeconds(31);
        service.resendOtp(new ResendRegistrationOtpRequest(emailReq.registrationId(), "resend@example.com"));
        assertThat(store.get(smsReq.registrationId()).getOtpHash()).isEqualTo(originalSmsHash);
        String resentEmailOtp = lastEmailOtp.get();
        String resentEmailHash = store.get(emailReq.registrationId()).getOtpHash();

        // SMS resend succeeds immediately (EMAIL resend did not touch SMS cooldown).
        service.resendOtp(new ResendRegistrationOtpRequest(smsReq.registrationId(), null, "85512345678"));
        assertThat(store.get(emailReq.registrationId()).getOtpHash()).isEqualTo(resentEmailHash);
        String resentSmsOtp = lastSmsOtp.get();

        // Advance past cooldown again: SMS resend does not block EMAIL resend.
        clock.advanceSeconds(31);
        service.resendOtp(new ResendRegistrationOtpRequest(emailReq.registrationId(), "resend@example.com"));
        assertThat(lastEmailOtp.get()).isNotNull();
        assertThat(lastSmsOtp.get()).isEqualTo(resentSmsOtp);
        assertThat(originalEmailOtp).isNotNull();
        assertThat(originalSmsOtp).isNotNull();
        assertThat(resentEmailOtp).isNotNull();
    }

    @Test
    void scenarioE_conflictCleanupAndFailedAttemptsStayChannelIsolated() {
        Map<String, RegistrationEmailOtp> store = new HashMap<>();
        AtomicReference<String> lastEmailOtp = new AtomicReference<>();
        AtomicReference<String> lastSmsOtp = new AtomicReference<>();
        wireChannelAwareStore(store, lastEmailOtp, lastSmsOtp);

        RegisterOtpResponse emailReq = service.requestOtp(new RegisterRequest(
                "conflict@example.com", "EmailPass123", "Email E", "85512345678", UserRole.ENTREPRENEUR, "en", OtpChannel.EMAIL
        ));
        RegisterOtpResponse smsReq = service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS E", "012 345 678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ));

        // Failed verification attempt on SMS must not increment EMAIL attemptCount.
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                smsReq.registrationId(), null, "85512345678", "000000"
        ))).isInstanceOf(BadRequestException.class);
        assertThat(store.get(smsReq.registrationId()).getAttemptCount()).isEqualTo(1);
        assertThat(store.get(emailReq.registrationId()).getAttemptCount()).isZero();

        // Duplicate verified phone conflict on SMS resend deletes only SMS row; EMAIL row survives.
        when(userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull("85512345678")).thenReturn(true);
        assertThatThrownBy(() -> service.resendOtp(new ResendRegistrationOtpRequest(
                smsReq.registrationId(), null, "85512345678"
        ))).isInstanceOf(ConflictException.class);
        assertThat(store).containsOnlyKeys(emailReq.registrationId());

        // Re-create SMS row, then trigger duplicate EMAIL conflict on verify: SMS row must survive.
        when(userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull("85512345678")).thenReturn(false);
        RegisterOtpResponse smsReq2 = service.requestOtp(new RegisterRequest(
                null, "SmsPass123", "SMS E2", "012 345 678", UserRole.ENTREPRENEUR, "km", OtpChannel.SMS
        ));
        when(userRepository.existsByEmailIgnoreCase("conflict@example.com")).thenReturn(true);
        assertThatThrownBy(() -> service.verifyOtp(new VerifyRegistrationOtpRequest(
                emailReq.registrationId(), "conflict@example.com", lastEmailOtp.get()
        ))).isInstanceOf(ConflictException.class);
        assertThat(store).containsOnlyKeys(smsReq2.registrationId());

        // Expired OTP cleanup outside cooldown removes stale rows cleanly.
        clock.advanceSeconds(931);
        int purged = service.purgeExpiredRegistrations();
        assertThat(purged).isEqualTo(1);
        assertThat(store).isEmpty();
    }

    private void wireChannelAwareStore(
            Map<String, RegistrationEmailOtp> store,
            AtomicReference<String> lastEmailOtp,
            AtomicReference<String> lastSmsOtp
    ) {
        lenient().when(userRepository.existsByEmailIgnoreCase(anyString())).thenReturn(false);
        lenient().when(userRepository.existsByPhoneAndPhoneVerifiedAtIsNotNull(anyString())).thenReturn(false);
        lenient().when(userRepository.saveAndFlush(any(User.class))).thenAnswer(inv -> {
            User user = inv.getArgument(0);
            user.setId(UUID.randomUUID());
            user.setCreatedAt(clock.instant());
            return user;
        });
        lenient().when(jwtService.generateToken(any(User.class))).thenReturn("jwt-channel-test");
        lenient().when(jwtService.getExpirationMs()).thenReturn(86_400_000L);
        lenient().when(otpRepository.saveAndFlush(any(RegistrationEmailOtp.class))).thenAnswer(inv -> {
            RegistrationEmailOtp row = inv.getArgument(0);
            store.put(row.getRegistrationId(), row);
            return row;
        });
        lenient().when(otpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(anyString(), any(OtpChannel.class)))
                .thenAnswer(inv -> {
                    String email = inv.getArgument(0);
                    OtpChannel channel = inv.getArgument(1);
                    return store.values().stream()
                            .filter(o -> o.getOtpChannel() == channel && email.equalsIgnoreCase(o.getEmail()))
                            .max(Comparator.comparing(RegistrationEmailOtp::getLastSentAt));
                });
        lenient().when(otpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(anyString(), any(OtpChannel.class)))
                .thenAnswer(inv -> {
                    String phone = inv.getArgument(0);
                    OtpChannel channel = inv.getArgument(1);
                    return store.values().stream()
                            .filter(o -> o.getOtpChannel() == channel && phone.equals(o.getPhone()))
                            .max(Comparator.comparing(RegistrationEmailOtp::getLastSentAt));
                });
        lenient().when(otpRepository.findByRegistrationIdAndEmailAndOtpChannelForUpdate(anyString(), anyString(), any(OtpChannel.class)))
                .thenAnswer(inv -> {
                    String regId = inv.getArgument(0);
                    String email = inv.getArgument(1);
                    OtpChannel channel = inv.getArgument(2);
                    RegistrationEmailOtp row = store.get(regId);
                    return row != null && row.getOtpChannel() == channel && email.equalsIgnoreCase(row.getEmail())
                            ? Optional.of(row)
                            : Optional.empty();
                });
        lenient().when(otpRepository.findByRegistrationIdAndPhoneAndOtpChannelForUpdate(anyString(), anyString(), any(OtpChannel.class)))
                .thenAnswer(inv -> {
                    String regId = inv.getArgument(0);
                    String phone = inv.getArgument(1);
                    OtpChannel channel = inv.getArgument(2);
                    RegistrationEmailOtp row = store.get(regId);
                    return row != null && row.getOtpChannel() == channel && phone.equals(row.getPhone())
                            ? Optional.of(row)
                            : Optional.empty();
                });
        lenient().doAnswer(inv -> {
            String email = inv.getArgument(0);
            OtpChannel channel = inv.getArgument(1);
            store.values().removeIf(o -> o.getOtpChannel() == channel && email.equalsIgnoreCase(o.getEmail()));
            return null;
        }).when(otpRepository).deleteByEmailIgnoreCaseAndOtpChannel(anyString(), any(OtpChannel.class));
        lenient().doAnswer(inv -> {
            String phone = inv.getArgument(0);
            OtpChannel channel = inv.getArgument(1);
            store.values().removeIf(o -> o.getOtpChannel() == channel && phone.equals(o.getPhone()));
            return null;
        }).when(otpRepository).deleteByPhoneAndOtpChannel(anyString(), any(OtpChannel.class));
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
        lenient().doAnswer(inv -> {
            lastEmailOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(emailOtpSender).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
        lenient().doAnswer(inv -> {
            lastSmsOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(smsOtpSender).sendRegistrationOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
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
