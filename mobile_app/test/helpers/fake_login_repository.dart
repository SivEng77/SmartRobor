import 'dart:async';
import 'package:mobile_app/features/auth/models/forgot_password_models.dart';
import 'package:mobile_app/features/auth/models/login_request_model.dart';
import 'package:mobile_app/features/auth/models/register_request_model.dart';
import 'package:mobile_app/features/auth/repositories/login_repository.dart';

class _PendingRegistration {
  _PendingRegistration({
    required this.registrationId,
    required this.email,
    required this.fullName,
    required this.languagePreference,
    required this.otpCode,
  });

  final String registrationId;
  final String email;
  final String fullName;
  final String languagePreference;
  String otpCode;
}

class _PendingPasswordReset {
  _PendingPasswordReset({
    required this.resetId,
    required this.email,
    required this.otpCode,
  });

  final String resetId;
  final String email;
  String otpCode;
  String? resetToken;
}

/// In-memory auth fake keyed by registrationId / resetId.
class FakeLoginRepository extends LoginRepository {
  FakeLoginRepository({
    this.validRegistrationOtp = '654321',
    this.validResetOtp = '123456',
    this.loginShouldSucceed = true,
    this.requestOtpShouldSucceed = true,
    this.resendOtpShouldSucceed = true,
    this.failureStatusCode,
    this.failureMessageKey = 'login_error_invalid_credentials',
    this.failureServerMessage,
    this.resendCooldownSeconds = 30,
    this.verifyGate,
    this.resendGate,
    this.nextProfileResult,
    this.onGetCurrentUser,
  });

  final String validRegistrationOtp;
  final String validResetOtp;
  final bool loginShouldSucceed;
  final bool requestOtpShouldSucceed;
  final bool resendOtpShouldSucceed;
  final int? failureStatusCode;
  final String failureMessageKey;
  final String? failureServerMessage;
  final int resendCooldownSeconds;
  final Completer<void>? verifyGate;
  final Completer<void>? resendGate;
  ProfileFetchResult? nextProfileResult;
  LoginResult? nextLoginResult;
  OtpVerificationResult? nextVerifyRegistrationResult;
  Future<ProfileFetchResult> Function(String authorizationHeader)?
  onGetCurrentUser;

  final Map<String, _PendingRegistration> _pending = {};
  final Map<String, _PendingPasswordReset> _pendingResets = {};
  final Set<String> revokedTokens = {};
  int _nextId = 1;
  int _nextResetId = 1;
  int _nextTokenId = 1;

  LoginRequestModel? lastLoginRequest;
  RegisterRequestModel? lastRegisterRequest;
  String? lastRegistrationId;
  String? lastResendRegistrationId;
  String? lastVerifyRegistrationId;
  String? lastResetId;
  String? lastResendResetId;
  String? lastVerifiedResetId;
  String? lastResetToken;
  String? lastAuthHeader;
  int requestOtpCalls = 0;
  int resendOtpCalls = 0;
  int verifyOtpCalls = 0;
  int requestResetCalls = 0;
  int resendResetCalls = 0;
  int verifyResetCalls = 0;
  int confirmResetCalls = 0;
  int loginCalls = 0;
  int getCurrentUserCalls = 0;
  String? activeLoginToken;

  @override
  Future<LoginResult> login(LoginRequestModel request) async {
    loginCalls += 1;
    lastLoginRequest = request;
    await Future<void>.delayed(const Duration(milliseconds: 20));
    if (nextLoginResult != null) {
      return nextLoginResult!;
    }
    if (!loginShouldSucceed) {
      return LoginResult(
        success: false,
        statusCode: failureStatusCode ?? 401,
        messageKey: failureMessageKey,
        serverMessage: failureServerMessage,
      );
    }
    final token = 'fake-login-jwt-${_nextTokenId++}';
    activeLoginToken = token;
    return LoginResult(
      success: true,
      messageKey: 'login_success_message',
      userId: request.identifier.trim().toLowerCase(),
      session: AuthSessionModel(
        accessToken: token,
        tokenType: 'Bearer',
        expiresInMs: 86400000,
        user: UserProfileModel(
          id: '11111111-1111-4111-8111-111111111111',
          email: request.identifier.trim().toLowerCase(),
          fullName: 'Owner Demo',
          role: 'ENTREPRENEUR',
          accountStatus: 'ACTIVE',
          languagePreference: 'km',
          createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
        ),
      ),
    );
  }

  @override
  Future<LoginResult> requestRegistrationOtp(
    RegisterRequestModel request,
  ) async {
    requestOtpCalls += 1;
    lastRegisterRequest = request;
    await Future<void>.delayed(const Duration(milliseconds: 20));
    if (!requestOtpShouldSucceed) {
      return LoginResult(
        success: false,
        statusCode: failureStatusCode ?? 409,
        messageKey: failureMessageKey,
        serverMessage: failureServerMessage,
      );
    }
    final normalizedEmail = request.identifier.trim().toLowerCase();
    final regId = 'reg-${_nextId++}';
    final code = _nextId == 2
        ? validRegistrationOtp
        : '${100000 + _nextId}'.padLeft(6, '0');
    _pending[regId] = _PendingRegistration(
      registrationId: regId,
      email: normalizedEmail,
      fullName: request.fullName,
      languagePreference: request.languagePreference ?? 'km',
      otpCode: code,
    );
    lastRegistrationId = regId;

    return LoginResult(
      success: true,
      messageKey: 'verification_register_banner_body',
      userId: normalizedEmail,
      registrationId: regId,
      statusCode: 200,
      expiresInSeconds: 180,
      resendCooldownSeconds: resendCooldownSeconds,
    );
  }

  @override
  Future<LoginResult> resendRegistrationOtp({
    required String registrationId,
    required String email,
  }) async {
    resendOtpCalls += 1;
    lastResendRegistrationId = registrationId;
    if (resendGate != null) {
      await resendGate!.future;
    } else {
      await Future<void>.delayed(const Duration(milliseconds: 20));
    }
    if (!resendOtpShouldSucceed) {
      return LoginResult(
        success: false,
        statusCode: failureStatusCode ?? 429,
        messageKey: failureMessageKey,
        serverMessage: failureServerMessage,
      );
    }
    final entry = _pending[registrationId];
    if (entry == null || entry.email != email.trim().toLowerCase()) {
      return const LoginResult(
        success: false,
        statusCode: 400,
        messageKey: 'verification_error_resend_failed',
      );
    }
    entry.otpCode = validRegistrationOtp;
    return LoginResult(
      success: true,
      messageKey: 'verification_register_banner_body',
      userId: entry.email,
      registrationId: registrationId,
      statusCode: 200,
      expiresInSeconds: 180,
      resendCooldownSeconds: resendCooldownSeconds,
    );
  }

  @override
  Future<OtpVerificationResult> verifyRegistrationOtp({
    required String registrationId,
    required String email,
    required String code,
  }) async {
    verifyOtpCalls += 1;
    lastVerifyRegistrationId = registrationId;
    if (verifyGate != null) {
      await verifyGate!.future;
    } else {
      await Future<void>.delayed(const Duration(milliseconds: 20));
    }
    if (nextVerifyRegistrationResult != null) {
      return nextVerifyRegistrationResult!;
    }
    final normalizedEmail = email.trim().toLowerCase();
    final entry = _pending[registrationId];
    if (entry != null &&
        entry.email == normalizedEmail &&
        entry.otpCode == code) {
      _pending.removeWhere((_, value) => value.email == normalizedEmail);
      return OtpVerificationResult(
        success: true,
        messageKey: 'register_success_message',
        statusCode: 201,
        session: AuthSessionModel(
          accessToken: 'fake-verified-jwt',
          tokenType: 'Bearer',
          expiresInMs: 86400000,
          user: UserProfileModel(
            id: '22222222-2222-4222-8222-222222222222',
            email: normalizedEmail,
            fullName: entry.fullName,
            role: 'ENTREPRENEUR',
            accountStatus: 'ACTIVE',
            languagePreference: entry.languagePreference,
            createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
          ),
        ),
      );
    }
    return const OtpVerificationResult(
      success: false,
      statusCode: 400,
      messageKey: 'verification_error_wrong_code',
      serverMessage: 'Invalid verification code',
    );
  }

  @override
  Future<LoginResult> requestPasswordResetCode(
    String destination, {
    String? languagePreference,
  }) async {
    requestResetCalls += 1;
    await Future<void>.delayed(const Duration(milliseconds: 20));
    final normalizedEmail = destination.trim().toLowerCase();
    final resetId = 'reset-${_nextResetId++}';
    _pendingResets[resetId] = _PendingPasswordReset(
      resetId: resetId,
      email: normalizedEmail,
      otpCode: validResetOtp,
    );
    lastResetId = resetId;
    return LoginResult(
      success: true,
      messageKey: 'verification_banner_body',
      userId: normalizedEmail,
      resetId: resetId,
      statusCode: 200,
      expiresInSeconds: 180,
      resendCooldownSeconds: resendCooldownSeconds,
    );
  }

  @override
  Future<LoginResult> resendPasswordResetCode({
    required String resetId,
    required String email,
  }) async {
    resendResetCalls += 1;
    lastResendResetId = resetId;
    if (resendGate != null) {
      await resendGate!.future;
    } else {
      await Future<void>.delayed(const Duration(milliseconds: 20));
    }
    final entry = _pendingResets[resetId];
    if (entry == null || entry.email != email.trim().toLowerCase()) {
      return const LoginResult(
        success: false,
        statusCode: 400,
        messageKey: 'verification_error_resend_failed',
      );
    }
    entry.otpCode = validResetOtp;
    return LoginResult(
      success: true,
      messageKey: 'verification_banner_body',
      userId: entry.email,
      resetId: resetId,
      statusCode: 200,
      expiresInSeconds: 180,
      resendCooldownSeconds: resendCooldownSeconds,
    );
  }

  @override
  Future<OtpVerificationResult> verifyResetCode({
    required String resetId,
    required String destination,
    required String code,
  }) async {
    verifyResetCalls += 1;
    lastVerifiedResetId = resetId;
    if (verifyGate != null) {
      await verifyGate!.future;
    } else {
      await Future<void>.delayed(const Duration(milliseconds: 20));
    }
    final entry = _pendingResets[resetId];
    if (entry != null &&
        entry.email == destination.trim().toLowerCase() &&
        entry.resetToken == null &&
        entry.otpCode == code) {
      final token = 'reset-token-$resetId';
      entry.resetToken = token;
      lastResetToken = token;
      return OtpVerificationResult(
        success: true,
        messageKey: 'verification_success_message',
        resetId: resetId,
        resetToken: token,
        statusCode: 200,
        expiresInSeconds: 300,
      );
    }
    return const OtpVerificationResult(
      success: false,
      statusCode: 400,
      messageKey: 'verification_error_wrong_code',
    );
  }

  @override
  Future<OtpVerificationResult> resetPassword({
    required String resetId,
    required String destination,
    required String resetToken,
    required String newPassword,
  }) async {
    confirmResetCalls += 1;
    await Future<void>.delayed(const Duration(milliseconds: 20));
    final entry = _pendingResets[resetId];
    if (entry != null &&
        entry.email == destination.trim().toLowerCase() &&
        entry.resetToken == resetToken) {
      if (activeLoginToken != null) {
        revokedTokens.add(activeLoginToken!);
      }
      _pendingResets.removeWhere(
        (_, value) => value.email == destination.trim().toLowerCase(),
      );
      return const OtpVerificationResult(
        success: true,
        messageKey: 'password_changed_description',
        statusCode: 200,
      );
    }
    return const OtpVerificationResult(
      success: false,
      statusCode: 400,
      messageKey: 'reset_password_error_session_expired',
    );
  }

  @override
  Future<ProfileFetchResult> getCurrentUser(String authorizationHeader) async {
    getCurrentUserCalls += 1;
    lastAuthHeader = authorizationHeader;
    if (onGetCurrentUser != null) {
      return onGetCurrentUser!(authorizationHeader);
    }
    final token = authorizationHeader.replaceFirst('Bearer ', '').trim();
    if (revokedTokens.contains(token)) {
      return const ProfileFetchResult(
        status: ProfileFetchStatus.unauthorized,
        statusCode: 401,
        messageKey: 'auth_error_session_expired',
        serverMessage: 'Authentication required',
      );
    }
    if (nextProfileResult != null) {
      return nextProfileResult!;
    }
    return ProfileFetchResult(
      status: ProfileFetchStatus.success,
      statusCode: 200,
      profile: UserProfileModel(
        id: '22222222-2222-4222-8222-222222222222',
        email: lastRegisterRequest?.identifier ?? 'sokha@smartrobor.com',
        fullName: lastRegisterRequest?.fullName ?? 'Sokha Chan',
        role: 'ENTREPRENEUR',
        accountStatus: 'ACTIVE',
        languagePreference: lastRegisterRequest?.languagePreference ?? 'km',
        createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
      ),
    );
  }
}
