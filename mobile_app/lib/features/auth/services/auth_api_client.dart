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
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
  }) async {
    try {
      final target = (destination ?? email ?? '').trim();
      final response = await post<dynamic>('/api/v1/auth/register/resend-otp', {
        'registrationId': registrationId.trim(),
        if (channel == OtpChannel.sms) 'phone': target else 'email': target,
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
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
    required String code,
  }) async {
    try {
      final target = (destination ?? email ?? '').trim();
      final response = await post<dynamic>('/api/v1/auth/register/verify-otp', {
        'registrationId': registrationId.trim(),
        'otpCode': code.trim(),
        if (channel == OtpChannel.sms) 'phone': target else 'email': target,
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
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
    String? languagePreference,
  }) async {
    try {
      final lang = (languagePreference == 'km' || languagePreference == 'en')
          ? languagePreference
          : 'km';
      final target = (destination ?? email ?? '').trim();
      final body = <String, dynamic>{
        'languagePreference': lang,
        if (channel == OtpChannel.sms) 'phone': target else 'email': target,
      };
      final response = await post<dynamic>(
        '/api/v1/auth/password-reset/request-otp',
        body,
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
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
  }) async {
    try {
      final target = (destination ?? email ?? '').trim();
      final body = <String, dynamic>{
        'resetId': resetId.trim(),
        if (channel == OtpChannel.sms) 'phone': target else 'email': target,
      };
      final response = await post<dynamic>(
        '/api/v1/auth/password-reset/resend-otp',
        body,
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
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
    required String code,
  }) async {
    try {
      final target = (destination ?? email ?? '').trim();
      final body = <String, dynamic>{
        'resetId': resetId.trim(),
        'otpCode': code.trim(),
        if (channel == OtpChannel.sms) 'phone': target else 'email': target,
      };
      final response = await post<dynamic>(
        '/api/v1/auth/password-reset/verify-otp',
        body,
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
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
    required String resetToken,
    required String newPassword,
  }) async {
    try {
      final target = (destination ?? email ?? '').trim();
      final body = <String, dynamic>{
        'resetId': resetId.trim(),
        'resetToken': resetToken.trim(),
        'newPassword': newPassword,
        if (channel == OtpChannel.sms) 'phone': target else 'email': target,
      };
      final response = await post<dynamic>(
        '/api/v1/auth/password-reset/confirm',
        body,
      );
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
      final channel = _parseOtpChannel(data?['channel']);
      final phone = data?['phone']?.toString().trim();
      return LoginResult(
        success: true,
        messageKey: channel == OtpChannel.sms
            ? 'verification_sms_banner_body'
            : 'verification_banner_body',
        userId: data?['email']?.toString(),
        phone: (phone != null && phone.isNotEmpty) ? phone : null,
        channel: channel,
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
      final channel = _parseOtpChannel(data?['channel']);
      final phone = data?['phone']?.toString().trim();
      return LoginResult(
        success: true,
        messageKey: channel == OtpChannel.sms
            ? 'verification_sms_register_banner_body'
            : 'verification_register_banner_body',
        userId: data?['email']?.toString(),
        phone: (phone != null && phone.isNotEmpty) ? phone : null,
        channel: channel,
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
          userId: session.user.email ?? session.user.phone,
          phone: session.user.phone,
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

  static OtpChannel _parseOtpChannel(dynamic raw) {
    if (raw is String && raw.trim().toUpperCase() == 'SMS') {
      return OtpChannel.sms;
    }
    return OtpChannel.email;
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
