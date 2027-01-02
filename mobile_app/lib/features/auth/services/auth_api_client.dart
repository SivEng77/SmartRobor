import 'dart:async';
import 'dart:convert';
import 'package:get/get.dart';
import '../../../core/config/api_config.dart';
import '../models/forgot_password_models.dart';
import '../models/login_request_model.dart';
import '../models/register_request_model.dart';

/// GetConnect client for auth & OTP endpoints.
class AuthApiClient extends GetConnect {
  AuthApiClient({String? baseUrlOverride}) {
    httpClient.baseUrl = baseUrlOverride ?? ApiConfig.baseUrl;
    httpClient.timeout = const Duration(seconds: 15);
    httpClient.defaultContentType = 'application/json';
  }

  Future<LoginResult> requestRegistrationOtp(
    RegisterRequestModel request,
  ) async {
    try {
      final response = await post<dynamic>(
        '/api/v1/auth/register/request-otp',
        request.toJson(),
      );
      return parseOtpDispatchResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
        fallbackErrorKey: 'register_error_server',
      );
    } catch (_) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<LoginResult> resendRegistrationOtp({
    required String registrationId,
    required String email,
  }) async {
    try {
      final response = await post<dynamic>('/api/v1/auth/register/resend-otp', {
        'registrationId': registrationId.trim(),
        'email': email.trim(),
      });
      return parseOtpDispatchResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
        fallbackErrorKey: 'verification_error_resend_failed',
      );
    } catch (_) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<OtpVerificationResult> verifyRegistrationOtp({
    required String registrationId,
    required String email,
    required String code,
  }) async {
    try {
      final response = await post<dynamic>('/api/v1/auth/register/verify-otp', {
        'registrationId': registrationId.trim(),
        'email': email.trim(),
        'otpCode': code.trim(),
      });
      return parseVerifyOtpResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
      );
    } catch (_) {
      return const OtpVerificationResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<LoginResult> login(LoginRequestModel request) async {
    try {
      final response = await post<dynamic>(
        '/api/v1/auth/login',
        request.toJson(),
      );
      return parseAuthSessionResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
        successMessageKey: 'login_success_message',
        fallbackErrorKey: 'login_error_invalid_credentials',
      );
    } catch (_) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<ProfileFetchResult> getCurrentUser(String authorizationHeader) async {
    try {
      final response = await get<dynamic>(
        '/api/v1/auth/me',
        headers: {'Authorization': authorizationHeader},
      );
      final statusText = (response.statusText ?? '').toLowerCase();
      final isTimeout =
          statusText.contains('timeout') || statusText.contains('timed out');
      return parseProfileResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
        isTimeout: isTimeout,
      );
    } on TimeoutException {
      return const ProfileFetchResult(
        status: ProfileFetchStatus.timeout,
        messageKey: 'auth_error_timeout',
      );
    } catch (_) {
      return const ProfileFetchResult(
        status: ProfileFetchStatus.networkError,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<LoginResult> requestPasswordResetOtp({
    required String email,
    String? languagePreference,
  }) async {
    try {
      final lang = (languagePreference == 'km' || languagePreference == 'en')
          ? languagePreference
          : 'km';
      final response = await post<dynamic>(
        '/api/v1/auth/password-reset/request-otp',
        {'email': email.trim(), 'languagePreference': lang},
      );
      return parsePasswordResetDispatchResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
        fallbackErrorKey: 'forgot_password_error_server',
      );
    } catch (_) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<LoginResult> resendPasswordResetOtp({
    required String resetId,
    required String email,
  }) async {
    try {
      final response = await post<dynamic>(
        '/api/v1/auth/password-reset/resend-otp',
        {'resetId': resetId.trim(), 'email': email.trim()},
      );
      return parsePasswordResetDispatchResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
        fallbackErrorKey: 'verification_error_resend_failed',
      );
    } catch (_) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<OtpVerificationResult> verifyPasswordResetOtp({
    required String resetId,
    required String email,
    required String code,
  }) async {
    try {
      final response = await post<dynamic>(
        '/api/v1/auth/password-reset/verify-otp',
        {
          'resetId': resetId.trim(),
          'email': email.trim(),
          'otpCode': code.trim(),
        },
      );
      return parseVerifyPasswordResetOtpResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
      );
    } catch (_) {
      return const OtpVerificationResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  Future<OtpVerificationResult> confirmPasswordReset({
    required String resetId,
    required String email,
    required String resetToken,
    required String newPassword,
  }) async {
    try {
      final response =
          await post<dynamic>('/api/v1/auth/password-reset/confirm', {
            'resetId': resetId.trim(),
            'email': email.trim(),
            'resetToken': resetToken.trim(),
            'newPassword': newPassword,
          });
      return parseConfirmPasswordResetResponse(
        statusCode: response.statusCode,
        body: response.body,
        hasConnectionError: response.status.connectionError,
      );
    } catch (_) {
      return const OtpVerificationResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }
  }

  static LoginResult parsePasswordResetDispatchResponse({
    required int? statusCode,
    required dynamic body,
    bool hasConnectionError = false,
    String fallbackErrorKey = 'forgot_password_error_server',
  }) {
    if (hasConnectionError || statusCode == null) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }

    final map = decodeMap(body);
    if (statusCode >= 200 && statusCode < 300) {
      final data = extractDataMap(map);
      final resetId = data?['resetId']?.toString().trim();
      if (resetId == null || resetId.isEmpty) {
        return const LoginResult(
          success: false,
          messageKey: 'auth_error_unexpected_response',
        );
      }
      return LoginResult(
        success: true,
        messageKey: 'verification_banner_body',
        userId: data?['email']?.toString(),
        resetId: resetId,
        statusCode: statusCode,
        expiresInSeconds: parseInt(data?['expiresInSeconds']) ?? 180,
        resendCooldownSeconds: parseInt(data?['resendCooldownSeconds']) ?? 30,
      );
    }

    return LoginResult(
      success: false,
      statusCode: statusCode,
      serverMessage: extractErrorMessage(map),
      fieldErrors: extractFieldErrors(map),
      messageKey: _mapErrorKey(statusCode, fallbackErrorKey),
    );
  }

  static OtpVerificationResult parseVerifyPasswordResetOtpResponse({
    required int? statusCode,
    required dynamic body,
    bool hasConnectionError = false,
  }) {
    if (hasConnectionError || statusCode == null) {
      return const OtpVerificationResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }

    final map = decodeMap(body);
    if (statusCode >= 200 && statusCode < 300) {
      final data = extractDataMap(map);
      final resetId = data?['resetId']?.toString().trim();
      final resetToken = data?['resetToken']?.toString().trim();
      if (resetId == null ||
          resetId.isEmpty ||
          resetToken == null ||
          resetToken.isEmpty) {
        return const OtpVerificationResult(
          success: false,
          messageKey: 'auth_error_unexpected_response',
        );
      }
      return OtpVerificationResult(
        success: true,
        messageKey: 'verification_success_message',
        resetId: resetId,
        resetToken: resetToken,
        statusCode: statusCode,
        expiresInSeconds: parseInt(data?['resetTokenExpiresInSeconds']) ?? 300,
      );
    }

    return OtpVerificationResult(
      success: false,
      statusCode: statusCode,
      serverMessage: extractErrorMessage(map),
      messageKey: statusCode == 429
          ? 'verification_error_too_many_attempts'
          : 'verification_error_wrong_code',
    );
  }

  static OtpVerificationResult parseConfirmPasswordResetResponse({
    required int? statusCode,
    required dynamic body,
    bool hasConnectionError = false,
  }) {
    if (hasConnectionError || statusCode == null) {
      return const OtpVerificationResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }

    final map = decodeMap(body);
    if (statusCode >= 200 && statusCode < 300) {
      return OtpVerificationResult(
        success: true,
        messageKey: 'password_changed_description',
        statusCode: statusCode,
      );
    }

    return OtpVerificationResult(
      success: false,
      statusCode: statusCode,
      serverMessage: extractErrorMessage(map),
      messageKey: _mapErrorKey(statusCode, 'reset_password_error_failed'),
    );
  }

  static LoginResult parseOtpDispatchResponse({
    required int? statusCode,
    required dynamic body,
    bool hasConnectionError = false,
    String fallbackErrorKey = 'register_error_server',
  }) {
    if (hasConnectionError || statusCode == null) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }

    final map = decodeMap(body);
    if (statusCode >= 200 && statusCode < 300) {
      final data = extractDataMap(map);
      final registrationId = data?['registrationId']?.toString().trim();
      if (registrationId == null || registrationId.isEmpty) {
        return const LoginResult(
          success: false,
          messageKey: 'auth_error_unexpected_response',
        );
      }
      return LoginResult(
        success: true,
        messageKey: 'verification_register_banner_body',
        userId: data?['email']?.toString(),
        registrationId: registrationId,
        statusCode: statusCode,
        expiresInSeconds: parseInt(data?['expiresInSeconds']) ?? 180,
        resendCooldownSeconds: parseInt(data?['resendCooldownSeconds']) ?? 30,
      );
    }

    final serverMessage = extractErrorMessage(map);
    final fieldErrors = extractFieldErrors(map);
    return LoginResult(
      success: false,
      statusCode: statusCode,
      serverMessage: serverMessage,
      fieldErrors: fieldErrors,
      messageKey: _mapErrorKey(statusCode, fallbackErrorKey),
    );
  }

  static OtpVerificationResult parseVerifyOtpResponse({
    required int? statusCode,
    required dynamic body,
    bool hasConnectionError = false,
  }) {
    if (hasConnectionError || statusCode == null) {
      return const OtpVerificationResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }

    final map = decodeMap(body);
    if (statusCode >= 200 && statusCode < 300) {
      final data = extractDataMap(map);
      if (data == null) {
        return const OtpVerificationResult(
          success: false,
          messageKey: 'auth_error_unexpected_response',
        );
      }
      try {
        final session = AuthSessionModel.fromJson(data);
        return OtpVerificationResult(
          success: true,
          messageKey: 'register_success_message',
          session: session,
          statusCode: statusCode,
        );
      } on FormatException {
        return const OtpVerificationResult(
          success: false,
          messageKey: 'auth_error_unexpected_response',
        );
      }
    }

    final serverMessage = extractErrorMessage(map);
    return OtpVerificationResult(
      success: false,
      statusCode: statusCode,
      serverMessage: serverMessage,
      messageKey: statusCode == 429
          ? 'verification_error_too_many_attempts'
          : statusCode == 409
          ? 'register_error_email_exists'
          : 'verification_error_wrong_code',
    );
  }

  static LoginResult parseAuthSessionResponse({
    required int? statusCode,
    required dynamic body,
    bool hasConnectionError = false,
    String successMessageKey = 'login_success_message',
    String fallbackErrorKey = 'login_error_invalid_credentials',
  }) {
    if (hasConnectionError || statusCode == null) {
      return const LoginResult(
        success: false,
        messageKey: 'auth_error_network',
      );
    }

    final map = decodeMap(body);
    if (statusCode >= 200 && statusCode < 300) {
      final data = extractDataMap(map);
      if (data == null) {
        return const LoginResult(
          success: false,
          messageKey: 'auth_error_unexpected_response',
        );
      }
      try {
        final session = AuthSessionModel.fromJson(data);
        return LoginResult(
          success: true,
          messageKey: successMessageKey,
          userId: session.user.email,
          session: session,
          statusCode: statusCode,
        );
      } on FormatException {
        return const LoginResult(
          success: false,
          messageKey: 'auth_error_unexpected_response',
        );
      }
    }

    return LoginResult(
      success: false,
      statusCode: statusCode,
      serverMessage: extractErrorMessage(map),
      fieldErrors: extractFieldErrors(map),
      messageKey: _mapErrorKey(statusCode, fallbackErrorKey),
    );
  }

  static ProfileFetchResult parseProfileResponse({
    required int? statusCode,
    required dynamic body,
    bool hasConnectionError = false,
    bool isTimeout = false,
  }) {
    if (isTimeout) {
      return const ProfileFetchResult(
        status: ProfileFetchStatus.timeout,
        messageKey: 'auth_error_timeout',
      );
    }
    if (hasConnectionError || statusCode == null) {
      return const ProfileFetchResult(
        status: ProfileFetchStatus.networkError,
        messageKey: 'auth_error_network',
      );
    }

    final map = decodeMap(body);
    if (statusCode == 401) {
      return ProfileFetchResult(
        status: ProfileFetchStatus.unauthorized,
        statusCode: statusCode,
        messageKey: 'auth_error_session_expired',
        serverMessage: extractErrorMessage(map),
      );
    }
    if (statusCode == 403) {
      return ProfileFetchResult(
        status: ProfileFetchStatus.forbidden,
        statusCode: statusCode,
        messageKey: 'auth_error_forbidden',
        serverMessage: extractErrorMessage(map),
      );
    }
    if (statusCode < 200 || statusCode >= 300) {
      return ProfileFetchResult(
        status: ProfileFetchStatus.serverError,
        statusCode: statusCode,
        messageKey: statusCode == 503
            ? 'auth_error_service_unavailable'
            : 'home_profile_refresh_failed',
        serverMessage: extractErrorMessage(map),
      );
    }

    final data = extractDataMap(map);
    if (data == null) {
      return ProfileFetchResult(
        status: ProfileFetchStatus.malformedResponse,
        statusCode: statusCode,
        messageKey: 'auth_error_unexpected_response',
      );
    }
    // Never accept incomplete or wrongly typed payloads with fabricated defaults.
    try {
      return ProfileFetchResult(
        status: ProfileFetchStatus.success,
        statusCode: statusCode,
        profile: UserProfileModel.fromJson(data),
      );
    } on FormatException {
      return ProfileFetchResult(
        status: ProfileFetchStatus.malformedResponse,
        statusCode: statusCode,
        messageKey: 'auth_error_unexpected_response',
      );
    }
  }

  static Map<String, dynamic>? decodeMap(dynamic body) {
    if (body is Map) {
      return Map<String, dynamic>.from(body);
    }
    if (body is String && body.trim().isNotEmpty) {
      try {
        final decoded = jsonDecode(body);
        if (decoded is Map) {
          return Map<String, dynamic>.from(decoded);
        }
      } on FormatException {
        return null;
      }
    }
    return null;
  }

  static Map<String, dynamic>? extractDataMap(Map<String, dynamic>? map) {
    if (map == null) return null;
    final data = map['data'];
    if (data is Map) {
      return Map<String, dynamic>.from(data);
    }
    return null;
  }

  static String? extractErrorMessage(Map<String, dynamic>? map) {
    final msg = map?['message'];
    if (msg is String && msg.trim().isNotEmpty) {
      return msg.trim();
    }
    return null;
  }

  static Map<String, String>? extractFieldErrors(Map<String, dynamic>? map) {
    final raw = map?['fieldErrors'];
    if (raw is! Map || raw.isEmpty) {
      return null;
    }
    return raw.map((key, value) => MapEntry(key.toString(), value.toString()));
  }

  static int? parseInt(dynamic value) {
    if (value is num) return value.toInt();
    if (value is String) return int.tryParse(value);
    return null;
  }

  static String _mapErrorKey(int statusCode, String fallbackKey) {
    switch (statusCode) {
      case 401:
        return 'login_error_invalid_credentials';
      case 403:
        return 'auth_error_forbidden';
      case 409:
        return 'register_error_email_exists';
      case 429:
        return 'verification_error_too_many_attempts';
      case 503:
        return 'auth_error_service_unavailable';
      default:
        return fallbackKey;
    }
  }
}
