import 'package:flutter_test/flutter_test.dart';
import 'package:mobile_app/features/auth/models/login_request_model.dart';
import 'package:mobile_app/features/auth/models/register_request_model.dart';
import 'package:mobile_app/features/auth/services/auth_api_client.dart';

void main() {
  test('RegisterRequestModel serializes identifier to backend email field', () {
    const request = RegisterRequestModel(
      fullName: '  Sokha Chan  ',
      identifier: '  sokha@smartrobor.com  ',
      password: '  Pass1234  ',
      agreedToTerms: true,
      phone: ' 012345678 ',
      languagePreference: 'km',
    );

    final json = request.toJson();
    expect(json['email'], 'sokha@smartrobor.com');
    expect(json['fullName'], 'Sokha Chan');
    // Keep raw password untrimmed.
    expect(json['password'], '  Pass1234  ');
    expect(json['phone'], '012345678');
    expect(json['languagePreference'], 'km');
  });

  test(
    'parseOtpDispatchResponse parses success and 409/429/503/network errors',
    () {
      final ok = AuthApiClient.parseOtpDispatchResponse(
        statusCode: 200,
        body: {
          'data': {
            'registrationId': 'opaque-reg-123',
            'email': 'sokha@smartrobor.com',
            'expiresInSeconds': 180,
            'resendCooldownSeconds': 30,
          },
          'message': 'Verification code sent to your email',
        },
      );
      expect(ok.success, isTrue);
      expect(ok.registrationId, 'opaque-reg-123');
      expect(ok.userId, 'sokha@smartrobor.com');
      expect(ok.expiresInSeconds, 180);
      expect(ok.resendCooldownSeconds, 30);

      final missingRegId = AuthApiClient.parseOtpDispatchResponse(
        statusCode: 200,
        body: {
          'data': {
            'email': 'sokha@smartrobor.com',
            'expiresInSeconds': 180,
            'resendCooldownSeconds': 30,
          },
        },
      );
      expect(missingRegId.success, isFalse);
      expect(missingRegId.messageKey, 'auth_error_unexpected_response');

      final badRequest = AuthApiClient.parseOtpDispatchResponse(
        statusCode: 400,
        body: {
          'status': 400,
          'message': 'Validation failed',
          'fieldErrors': {'email': 'Email must be valid'},
        },
      );
      expect(badRequest.success, isFalse);
      expect(badRequest.statusCode, 400);
      expect(badRequest.fieldErrors?['email'], 'Email must be valid');

      final conflict = AuthApiClient.parseOtpDispatchResponse(
        statusCode: 409,
        body: {
          'status': 409,
          'message': 'An account with this email already exists',
        },
      );
      expect(conflict.messageKey, 'register_error_email_exists');

      final rateLimit = AuthApiClient.parseOtpDispatchResponse(
        statusCode: 429,
        body: {'status': 429, 'message': 'Please wait 20 seconds'},
      );
      expect(rateLimit.messageKey, 'verification_error_too_many_attempts');

      final unavailable = AuthApiClient.parseOtpDispatchResponse(
        statusCode: 503,
        body: {'status': 503, 'message': 'SMTP down'},
      );
      expect(unavailable.messageKey, 'auth_error_service_unavailable');

      final networkErr = AuthApiClient.parseOtpDispatchResponse(
        statusCode: null,
        body: null,
        hasConnectionError: true,
      );
      expect(networkErr.messageKey, 'auth_error_network');
    },
  );

  test(
    'parseVerifyOtpResponse and parseAuthSessionResponse parse JWT session JSON',
    () {
      final body = {
        'data': {
          'accessToken': 'jwt-abc',
          'tokenType': 'Bearer',
          'expiresInMs': 86400000,
          'user': {
            'id': 'uuid-1',
            'email': 'sokha@smartrobor.com',
            'fullName': 'Sokha Chan',
            'phone': '012345678',
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'languagePreference': 'km',
          },
        },
      };

      final verified = AuthApiClient.parseVerifyOtpResponse(
        statusCode: 201,
        body: body,
      );
      expect(verified.success, isTrue);
      expect(verified.session?.accessToken, 'jwt-abc');
      expect(verified.session?.user.accountStatus, 'ACTIVE');

      final login = AuthApiClient.parseAuthSessionResponse(
        statusCode: 200,
        body: body,
      );
      expect(login.success, isTrue);
      expect(login.session?.user.email, 'sokha@smartrobor.com');

      final unauthorized = AuthApiClient.parseAuthSessionResponse(
        statusCode: 401,
        body: {'status': 401, 'message': 'Invalid email or password'},
      );
      expect(unauthorized.success, isFalse);
      expect(unauthorized.messageKey, 'login_error_invalid_credentials');
      expect(unauthorized.serverMessage, 'Invalid email or password');

      final profile = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {'data': (body['data'] as Map<String, dynamic>)['user']},
      );
      expect(profile, isA<UserProfileModel>());
      expect(profile?.fullName, 'Sokha Chan');
    },
  );

  test(
    'password reset API response parsers handle success and error states',
    () {
      final dispatched = AuthApiClient.parsePasswordResetDispatchResponse(
        statusCode: 200,
        body: {
          'data': {
            'resetId': 'opaque-reset-1',
            'email': 'owner@smartrobor.com',
            'expiresInSeconds': 180,
            'resendCooldownSeconds': 30,
          },
        },
      );
      expect(dispatched.success, isTrue);
      expect(dispatched.resetId, 'opaque-reset-1');
      expect(dispatched.expiresInSeconds, 180);

      final missingResetId = AuthApiClient.parsePasswordResetDispatchResponse(
        statusCode: 200,
        body: {
          'data': {'email': 'owner@smartrobor.com'},
        },
      );
      expect(missingResetId.success, isFalse);
      expect(missingResetId.messageKey, 'auth_error_unexpected_response');

      final verified = AuthApiClient.parseVerifyPasswordResetOtpResponse(
        statusCode: 200,
        body: {
          'data': {
            'resetId': 'opaque-reset-1',
            'email': 'owner@smartrobor.com',
            'resetToken': 'single-use-token-abc',
            'resetTokenExpiresInSeconds': 300,
          },
        },
      );
      expect(verified.success, isTrue);
      expect(verified.resetToken, 'single-use-token-abc');
      expect(verified.expiresInSeconds, 300);

      final locked = AuthApiClient.parseVerifyPasswordResetOtpResponse(
        statusCode: 429,
        body: {
          'status': 429,
          'message': 'Too many failed verification attempts',
        },
      );
      expect(locked.success, isFalse);
      expect(locked.messageKey, 'verification_error_too_many_attempts');

      final confirmed = AuthApiClient.parseConfirmPasswordResetResponse(
        statusCode: 200,
        body: {'data': null, 'message': 'Password has been reset successfully'},
      );
      expect(confirmed.success, isTrue);

      final expiredConfirm = AuthApiClient.parseConfirmPasswordResetResponse(
        statusCode: 400,
        body: {'status': 400, 'message': 'Invalid password reset token'},
      );
      expect(expiredConfirm.success, isFalse);
      expect(expiredConfirm.serverMessage, 'Invalid password reset token');
    },
  );
}
