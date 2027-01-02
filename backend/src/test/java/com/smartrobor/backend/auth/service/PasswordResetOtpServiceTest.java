package com.smartrobor.backend.auth.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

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
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.repository.PasswordResetOtpRepository;
import com.smartrobor.backend.auth.repository.UserRepository;
import com.smartrobor.backend.common.exception.BadRequestException;
import com.smartrobor.backend.common.exception.ServiceUnavailableException;
import com.smartrobor.backend.common.exception.TooManyRequestsException;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

@ExtendWith(MockitoExtension.class)
class PasswordResetOtpServiceTest {

    private static final Instant START = Instant.parse("2026-12-31T10:00:00Z");

    @Mock
    private PasswordResetOtpRepository resetOtpRepository;

    @Mock
    private UserRepository userRepository;

    @Mock
    private EmailOtpSender emailOtpSender;

    @Mock
    private SmsOtpSender smsOtpSender;

    private PasswordEncoder passwordEncoder;
    private AuthOtpProperties otpProperties;
    private MutableClock clock;
    private PasswordResetOtpService service;

    @BeforeEach
    void setUp() {
        passwordEncoder = new BCryptPasswordEncoder();
        otpProperties = new AuthOtpProperties();
        otpProperties.setExpirySeconds(180);
        otpProperties.setRegistrationLifetimeSeconds(900);
        otpProperties.setResetTokenLifetimeSeconds(300);
        otpProperties.setResendCooldownSeconds(30);
        otpProperties.setMaxAttempts(5);

        clock = new MutableClock(START);
        service = new PasswordResetOtpService(
                resetOtpRepository,
                userRepository,
                passwordEncoder,
                emailOtpSender,
                smsOtpSender,
                otpProperties,
                clock,
                Runnable::run
        );
    }

    @Test
    void unknownSuspendedAndActiveAccountsShareConsistentRequestCooldownAndResendFlow() {
        User active = buildUser("active@example.com", "OldPass123", AccountStatus.ACTIVE);
        User suspended = buildUser("suspended@example.com", "OldPass123", AccountStatus.SUSPENDED);
        Map<String, PasswordResetOtp> store = new HashMap<>();

        lenient().when(userRepository.findByEmailIgnoreCase("missing@example.com")).thenReturn(Optional.empty());
        lenient().when(userRepository.findByEmailIgnoreCase("suspended@example.com")).thenReturn(Optional.of(suspended));
        lenient().when(userRepository.findByEmailIgnoreCase("active@example.com")).thenReturn(Optional.of(active));
        lenient().when(userRepository.findById(suspended.getId())).thenReturn(Optional.of(suspended));
        lenient().when(userRepository.findById(active.getId())).thenReturn(Optional.of(active));
        lenient().when(resetOtpRepository.saveAndFlush(any(PasswordResetOtp.class))).thenAnswer(inv -> {
            PasswordResetOtp row = inv.getArgument(0);
            store.put(row.getResetId(), row);
            return row;
        });
        lenient().when(resetOtpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc(anyString(), eq(OtpChannel.EMAIL)))
                .thenAnswer(inv -> {
                    String email = inv.getArgument(0, String.class);
                    return store.values().stream()
                            .filter(o -> o.getOtpChannel() == OtpChannel.EMAIL && email.equalsIgnoreCase(o.getEmail()))
                            .max(Comparator.comparing(PasswordResetOtp::getLastSentAt));
                });
        lenient().when(resetOtpRepository.findByResetIdAndEmailAndOtpChannelForUpdate(anyString(), anyString(), eq(OtpChannel.EMAIL)))
                .thenAnswer(inv -> {
                    PasswordResetOtp row = store.get(inv.getArgument(0, String.class));
                    if (row == null || row.getOtpChannel() != OtpChannel.EMAIL
                            || !inv.getArgument(1, String.class).equalsIgnoreCase(row.getEmail())) {
                        return Optional.empty();
                    }
                    return Optional.of(row);
                });

        PasswordResetOtpResponse missingResp = service.requestOtp(
                new RequestPasswordResetOtpRequest("missing@example.com", "km")
        );
        PasswordResetOtpResponse suspendedResp = service.requestOtp(
                new RequestPasswordResetOtpRequest("suspended@example.com", "en")
        );
        PasswordResetOtpResponse activeResp = service.requestOtp(
                new RequestPasswordResetOtpRequest("active@example.com", "en")
        );

        assertThat(missingResp.expiresInSeconds()).isEqualTo(180);
        assertThat(suspendedResp.expiresInSeconds()).isEqualTo(180);
        assertThat(activeResp.expiresInSeconds()).isEqualTo(180);
        assertThat(store.get(missingResp.resetId()).getUserId()).isNull();
        assertThat(store.get(suspendedResp.resetId()).getUserId()).isNull();
        assertThat(store.get(activeResp.resetId()).getUserId()).isEqualTo(active.getId());

        // Same 429 cooldown for unknown, suspended, and active emails.
        assertThatThrownBy(() -> service.requestOtp(new RequestPasswordResetOtpRequest("missing@example.com", "km")))
                .isInstanceOf(TooManyRequestsException.class);
        assertThatThrownBy(() -> service.requestOtp(new RequestPasswordResetOtpRequest("suspended@example.com", "en")))
                .isInstanceOf(TooManyRequestsException.class);
        assertThatThrownBy(() -> service.resendOtp(new ResendPasswordResetOtpRequest(missingResp.resetId(), "missing@example.com")))
                .isInstanceOf(TooManyRequestsException.class);

        // Advance past cooldown and suspend active user mid-flow.
        clock.advanceSeconds(31);
        active.setAccountStatus(AccountStatus.SUSPENDED);

        PasswordResetOtpResponse missingResend = service.resendOtp(
                new ResendPasswordResetOtpRequest(missingResp.resetId(), "missing@example.com")
        );
        PasswordResetOtpResponse suspendedResend = service.resendOtp(
                new ResendPasswordResetOtpRequest(suspendedResp.resetId(), "suspended@example.com")
        );
        PasswordResetOtpResponse activeResend = service.resendOtp(
                new ResendPasswordResetOtpRequest(activeResp.resetId(), "active@example.com")
        );
        assertThat(missingResend.resetId()).isEqualTo(missingResp.resetId());
        assertThat(suspendedResend.resetId()).isEqualTo(suspendedResp.resetId());
        assertThat(activeResend.resetId()).isEqualTo(activeResp.resetId());

        // Only the initial active request sent email.
        verify(emailOtpSender).sendPasswordResetOtp(eq("active@example.com"), anyString(), anyString(), anyString(), anyInt());
        verify(emailOtpSender, never()).sendPasswordResetOtp(eq("missing@example.com"), anyString(), anyString(), anyString(), anyInt());
        verify(emailOtpSender, never()).sendPasswordResetOtp(eq("suspended@example.com"), anyString(), anyString(), anyString(), anyInt());
    }

    @Test
    void asyncMailFailureOrDelayDoesNotBlockOrFailRequestOtp() throws Exception {
        User active = buildUser("async@example.com", "OldPass123", AccountStatus.ACTIVE);
        ExecutorService executor = Executors.newSingleThreadExecutor();
        CountDownLatch enteredMail = new CountDownLatch(1);
        CountDownLatch releaseMail = new CountDownLatch(1);
        try {
            PasswordResetOtpService asyncService = new PasswordResetOtpService(
                    resetOtpRepository, userRepository, passwordEncoder, emailOtpSender, otpProperties, clock, executor
            );
            when(userRepository.findByEmailIgnoreCase("async@example.com")).thenReturn(Optional.of(active));
            when(resetOtpRepository.saveAndFlush(any(PasswordResetOtp.class))).thenAnswer(inv -> inv.getArgument(0));
            doAnswer(inv -> {
                enteredMail.countDown();
                releaseMail.await(5, TimeUnit.SECONDS);
                throw new ServiceUnavailableException("SMTP down");
            }).when(emailOtpSender).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

            long startMs = System.currentTimeMillis();
            PasswordResetOtpResponse resp = asyncService.requestOtp(
                    new RequestPasswordResetOtpRequest("async@example.com", "en")
            );
            long elapsedMs = System.currentTimeMillis() - startMs;

            assertThat(resp.resetId()).isNotBlank();
            assertThat(elapsedMs).isLessThan(1000L);
            assertThat(enteredMail.await(3, TimeUnit.SECONDS)).isTrue();
            releaseMail.countDown();
        } finally {
            releaseMail.countDown();
            executor.shutdownNow();
        }
    }

    @Test
    void fullFlowWithConcurrentResetAttemptsIsolatesOtpAndSingleUseResetToken() {
        User user = buildUser("owner@example.com", "OldPassword123", AccountStatus.ACTIVE);
        Map<String, PasswordResetOtp> store = new HashMap<>();
        AtomicReference<String> lastOtp = new AtomicReference<>();

        lenient().when(userRepository.findByEmailIgnoreCase("owner@example.com")).thenReturn(Optional.of(user));
        lenient().when(userRepository.findById(user.getId())).thenReturn(Optional.of(user));
        lenient().when(userRepository.findByIdForUpdate(user.getId())).thenReturn(Optional.of(user));
        lenient().when(userRepository.saveAndFlush(any(User.class))).thenAnswer(inv -> inv.getArgument(0));
        lenient().when(resetOtpRepository.saveAndFlush(any(PasswordResetOtp.class))).thenAnswer(inv -> {
            PasswordResetOtp row = inv.getArgument(0);
            store.put(row.getResetId(), row);
            return row;
        });
        lenient().when(resetOtpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("owner@example.com", OtpChannel.EMAIL))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getOtpChannel() == OtpChannel.EMAIL)
                        .max(Comparator.comparing(PasswordResetOtp::getLastSentAt)));
        lenient().when(resetOtpRepository.findByResetIdAndEmailAndOtpChannelForUpdate(anyString(), eq("owner@example.com"), eq(OtpChannel.EMAIL)))
                .thenAnswer(inv -> Optional.ofNullable(store.get(inv.getArgument(0))));
        doAnswer(inv -> {
            UUID uid = inv.getArgument(0);
            store.values().removeIf(r -> r.getUserId().equals(uid));
            return null;
        }).when(resetOtpRepository).deleteByUserId(user.getId());
        doAnswer(inv -> {
            lastOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(emailOtpSender).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        // Attempt A
        PasswordResetOtpResponse reqA = service.requestOtp(new RequestPasswordResetOtpRequest("owner@example.com", "km"));
        String otpA = lastOtp.get();

        // Attempt B after cooldown
        clock.advanceSeconds(35);
        PasswordResetOtpResponse reqB = service.requestOtp(new RequestPasswordResetOtpRequest("owner@example.com", "en"));
        String otpB = lastOtp.get();

        assertThat(reqB.resetId()).isNotEqualTo(reqA.resetId());
        assertThat(store).hasSize(2);

        if (!otpA.equals(otpB)) {
            assertThatThrownBy(() -> service.verifyOtp(new VerifyPasswordResetOtpRequest(
                    reqA.resetId(), "owner@example.com", otpB
            ))).isInstanceOf(BadRequestException.class);
        }

        // Verify Attempt A -> single-use resetToken
        VerifyPasswordResetOtpResponse verified = service.verifyOtp(new VerifyPasswordResetOtpRequest(
                reqA.resetId(), "owner@example.com", otpA
        ));
        assertThat(verified.resetToken()).isNotBlank();
        assertThat(verified.resetTokenExpiresInSeconds()).isEqualTo(300);

        // OTP replay after verification is rejected
        assertThatThrownBy(() -> service.verifyOtp(new VerifyPasswordResetOtpRequest(
                reqA.resetId(), "owner@example.com", otpA
        ))).isInstanceOf(BadRequestException.class);

        // Wrong token rejected
        assertThatThrownBy(() -> service.confirmReset(new ConfirmPasswordResetRequest(
                reqA.resetId(), "owner@example.com", "wrong-token", "NewStrongPass123"
        ))).isInstanceOf(BadRequestException.class);

        // Reject Khmer password > 72 UTF-8 bytes.
        assertThatThrownBy(() -> service.confirmReset(new ConfirmPasswordResetRequest(
                reqA.resetId(), "owner@example.com", verified.resetToken(), "ក".repeat(25)
        ))).isInstanceOf(BadRequestException.class);

        // Confirm saves raw password and clears all resets.
        String newPassword = "  សួស្តីPass123  ";
        service.confirmReset(new ConfirmPasswordResetRequest(
                reqA.resetId(), "owner@example.com", verified.resetToken(), newPassword
        ));

        assertThat(passwordEncoder.matches(newPassword, user.getPasswordHash())).isTrue();
        assertThat(passwordEncoder.matches("OldPassword123", user.getPasswordHash())).isFalse();
        assertThat(user.getTokenVersion()).isEqualTo(1L);
        assertThat(store).isEmpty();
    }

    @Test
    void resendJustBeforeAbsoluteExpiryKeepsCooldownForNewRequest() {
        User user = buildUser("edge@example.com", "OldPass123", AccountStatus.ACTIVE);
        Map<String, PasswordResetOtp> store = new HashMap<>();

        lenient().when(userRepository.findByEmailIgnoreCase("edge@example.com")).thenReturn(Optional.of(user));
        lenient().when(userRepository.findById(user.getId())).thenReturn(Optional.of(user));
        lenient().when(resetOtpRepository.saveAndFlush(any(PasswordResetOtp.class))).thenAnswer(inv -> {
            PasswordResetOtp row = inv.getArgument(0);
            store.put(row.getResetId(), row);
            return row;
        });
        lenient().when(resetOtpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("edge@example.com", OtpChannel.EMAIL))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getOtpChannel() == OtpChannel.EMAIL)
                        .max(Comparator.comparing(PasswordResetOtp::getLastSentAt)));
        lenient().when(resetOtpRepository.findByResetIdAndEmailAndOtpChannelForUpdate(anyString(), eq("edge@example.com"), eq(OtpChannel.EMAIL)))
                .thenAnswer(inv -> Optional.ofNullable(store.get(inv.getArgument(0))));
        lenient().when(resetOtpRepository.deleteExpiredOutsideCooldown(any(Instant.class), any(Instant.class)))
                .thenAnswer(inv -> {
                    Instant reqCutoff = inv.getArgument(0);
                    Instant cooldownCutoff = inv.getArgument(1);
                    int before = store.size();
                    store.values().removeIf(o ->
                            !o.getRequestExpiresAt().isAfter(reqCutoff)
                                    && !o.getLastSentAt().isAfter(cooldownCutoff));
                    return before - store.size();
                });

        PasswordResetOtpResponse first = service.requestOtp(new RequestPasswordResetOtpRequest("edge@example.com", "km"));

        // t=890s: OTP expiry capped to 10s.
        clock.set(START.plusSeconds(890));
        PasswordResetOtpResponse resent = service.resendOtp(new ResendPasswordResetOtpRequest(
                first.resetId(), "edge@example.com"
        ));
        assertThat(resent.expiresInSeconds()).isEqualTo(10);

        // t=901s: expired, but 30s cooldown still blocks.
        clock.set(START.plusSeconds(901));
        assertThatThrownBy(() -> service.requestOtp(new RequestPasswordResetOtpRequest("edge@example.com", "km")))
                .isInstanceOf(TooManyRequestsException.class);
        assertThat(store).hasSize(1);

        // t=920s: cooldown ended -> purge and allow reset.
        clock.set(START.plusSeconds(920));
        PasswordResetOtpResponse next = service.requestOtp(new RequestPasswordResetOtpRequest("edge@example.com", "km"));
        assertThat(next.resetId()).isNotEqualTo(first.resetId());
        assertThat(store).hasSize(1).containsKey(next.resetId());
    }

    @Test
    void unverifiedPhoneNeverDispatchesSmsAndGatewayFailurePreservesAntiEnumeration() {
        User verifiedPhoneUser = buildUser(null, "OldPass123", AccountStatus.ACTIVE);
        verifiedPhoneUser.setPhone("85512345678");
        verifiedPhoneUser.setPhoneVerifiedAt(START);

        when(resetOtpRepository.saveAndFlush(any(PasswordResetOtp.class))).thenAnswer(inv -> inv.getArgument(0));
        when(resetOtpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc(anyString(), eq(OtpChannel.SMS)))
                .thenReturn(Optional.empty());
        when(userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull("855961234567")).thenReturn(Optional.empty());
        when(userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull("85512345678"))
                .thenReturn(Optional.of(verifiedPhoneUser));
        doAnswer(inv -> {
            throw new ServiceUnavailableException("Unable to send verification SMS right now. Please try again.");
        }).when(smsOtpSender).sendPasswordResetOtp(eq("85512345678"), anyString(), anyString(), anyString(), anyInt());

        PasswordResetOtpResponse unverifiedResp = service.requestOtp(
                new RequestPasswordResetOtpRequest(null, "096 123 4567", "km")
        );
        assertThat(unverifiedResp.channel()).isEqualTo(OtpChannel.SMS);
        assertThat(unverifiedResp.phone()).isEqualTo("855961234567");
        verify(smsOtpSender, never()).sendPasswordResetOtp(eq("855961234567"), anyString(), anyString(), anyString(), anyInt());

        PasswordResetOtpResponse failedDeliveryResp = service.requestOtp(
                new RequestPasswordResetOtpRequest(null, "012 345 678", "en")
        );
        assertThat(failedDeliveryResp.channel()).isEqualTo(OtpChannel.SMS);
        assertThat(failedDeliveryResp.phone()).isEqualTo("85512345678");
        assertThat(failedDeliveryResp.expiresInSeconds()).isEqualTo(180);
        verify(smsOtpSender).sendPasswordResetOtp(eq("85512345678"), anyString(), anyString(), eq("en"), eq(180));
    }

    @Test
    void confirmResetInvalidatesPendingSessionsAcrossBothChannelsAndRevokesTokens() {
        User user = buildUser("both@example.com", "OldPass123", AccountStatus.ACTIVE);
        user.setPhone("85512345678");
        user.setPhoneVerifiedAt(START);

        Map<String, PasswordResetOtp> store = new HashMap<>();
        AtomicReference<String> lastEmailOtp = new AtomicReference<>();
        AtomicReference<String> lastSmsOtp = new AtomicReference<>();

        lenient().when(userRepository.findByEmailIgnoreCase("both@example.com")).thenReturn(Optional.of(user));
        lenient().when(userRepository.findByPhoneAndPhoneVerifiedAtIsNotNull("85512345678")).thenReturn(Optional.of(user));
        lenient().when(userRepository.findById(user.getId())).thenReturn(Optional.of(user));
        lenient().when(userRepository.findByIdForUpdate(user.getId())).thenReturn(Optional.of(user));
        lenient().when(userRepository.saveAndFlush(any(User.class))).thenAnswer(inv -> inv.getArgument(0));
        lenient().when(resetOtpRepository.saveAndFlush(any(PasswordResetOtp.class))).thenAnswer(inv -> {
            PasswordResetOtp row = inv.getArgument(0);
            store.put(row.getResetId(), row);
            return row;
        });
        lenient().when(resetOtpRepository.findTopByEmailIgnoreCaseAndOtpChannelOrderByLastSentAtDesc("both@example.com", OtpChannel.EMAIL))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getOtpChannel() == OtpChannel.EMAIL && "both@example.com".equalsIgnoreCase(o.getEmail()))
                        .max(Comparator.comparing(PasswordResetOtp::getLastSentAt)));
        lenient().when(resetOtpRepository.findTopByPhoneAndOtpChannelOrderByLastSentAtDesc("85512345678", OtpChannel.SMS))
                .thenAnswer(inv -> store.values().stream()
                        .filter(o -> o.getOtpChannel() == OtpChannel.SMS && "85512345678".equals(o.getPhone()))
                        .max(Comparator.comparing(PasswordResetOtp::getLastSentAt)));
        lenient().when(resetOtpRepository.findByResetIdAndPhoneAndOtpChannelForUpdate(anyString(), eq("85512345678"), eq(OtpChannel.SMS)))
                .thenAnswer(inv -> {
                    PasswordResetOtp row = store.get(inv.getArgument(0, String.class));
                    return row != null && row.getOtpChannel() == OtpChannel.SMS ? Optional.of(row) : Optional.empty();
                });
        doAnswer(inv -> {
            UUID uid = inv.getArgument(0);
            store.values().removeIf(r -> uid.equals(r.getUserId()));
            return null;
        }).when(resetOtpRepository).deleteByUserId(user.getId());
        doAnswer(inv -> {
            lastEmailOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(emailOtpSender).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());
        doAnswer(inv -> {
            lastSmsOtp.set(inv.getArgument(2, String.class));
            return null;
        }).when(smsOtpSender).sendPasswordResetOtp(anyString(), anyString(), anyString(), anyString(), anyInt());

        // Start EMAIL and SMS reset sessions at the same instant (channel cooldowns are independent).
        PasswordResetOtpResponse emailReq = service.requestOtp(new RequestPasswordResetOtpRequest("both@example.com", "en"));
        PasswordResetOtpResponse smsReq = service.requestOtp(new RequestPasswordResetOtpRequest(null, "012 345 678", "km"));
        assertThat(store).hasSize(2).containsKeys(emailReq.resetId(), smsReq.resetId());
        assertThat(lastEmailOtp.get()).matches("\\d{6}");
        assertThat(lastSmsOtp.get()).matches("\\d{6}");

        // Confirm password reset on SMS: must wipe BOTH EMAIL and SMS sessions for this user and bump tokenVersion.
        VerifyPasswordResetOtpResponse smsVerified = service.verifyOtp(
                new VerifyPasswordResetOtpRequest(smsReq.resetId(), null, "85512345678", lastSmsOtp.get())
        );
        service.confirmReset(new ConfirmPasswordResetRequest(
                smsReq.resetId(), null, "012345678", smsVerified.resetToken(), "BrandNewPass123!"
        ));

        verify(resetOtpRepository).deleteByUserId(user.getId());
        verify(resetOtpRepository).deleteByPhoneAndOtpChannel("85512345678", OtpChannel.SMS);
        assertThat(store).isEmpty();
        assertThat(user.getTokenVersion()).isEqualTo(1L);
        assertThat(passwordEncoder.matches("BrandNewPass123!", user.getPasswordHash())).isTrue();
    }

    private User buildUser(String email, String rawPassword, AccountStatus status) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail(email);
        user.setFullName("Sokha Chan");
        user.setPasswordHash(passwordEncoder.encode(rawPassword));
        user.setRole(UserRole.ENTREPRENEUR);
        user.setAccountStatus(status);
        user.setLanguagePreference("km");
        user.setCreatedAt(START);
        return user;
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
