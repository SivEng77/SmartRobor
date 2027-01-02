import 'package:flutter_test/flutter_test.dart';
import 'package:mobile_app/core/validation/phone_validator.dart';
import 'package:mobile_app/features/auth/models/forgot_password_models.dart';
import 'package:mobile_app/features/auth/models/login_request_model.dart';
import 'package:mobile_app/features/auth/models/register_request_model.dart';
import 'package:mobile_app/features/auth/services/auth_api_client.dart';

void main() {
  test(
    'PhoneValidator normalizes Cambodian formats to PlasGate canonical digits',
    () {
      expect(PhoneValidator.normalize('012345678'), '85512345678');
      expect(PhoneValidator.normalize('012 345 678'), '85512345678');
      expect(PhoneValidator.normalize('+855 12-345-678'), '85512345678');
      expect(PhoneValidator.normalize('+855 (012) 345 678'), '85512345678');
      expect(PhoneValidator.normalize('855012345678'), '85512345678');
      expect(PhoneValidator.normalize('096 123 4567'), '855961234567');
      expect(PhoneValidator.normalize('+855961234567'), '855961234567');
      expect(PhoneValidator.formatDisplay('85512345678'), '+855 12 345 678');
      expect(PhoneValidator.formatDisplay('855961234567'), '+855 96 123 4567');
    },
  );

  test('PhoneValidator rejects invalid or non-Cambodian numbers', () {
    for (final invalid in [
      '',
      '   ',
      '12345',
      '0012345678',
      '+1 415 555 2671',
      '+855 00 123 456',
      '855123456',
      '8551234567890',
      '012abc678',
      'owner@smartrobor.com',
    ]) {
      expect(PhoneValidator.isValid(invalid), isFalse, reason: invalid);
    }
  });

  test('LoginRequestModel and RegisterRequestModel serialize SMS fields', () {
    const phoneLogin = LoginRequestModel(
      identifier: '012 345 678',
      password: '  Pass 1234  ',
      rememberMe: true,
      isPhone: true,
    );
    expect(phoneLogin.toJson(), {
      'phone': '85512345678',
      'password': '  Pass 1234  ',
    });

    const smsRegister = RegisterRequestModel(
      fullName: 'Sokha Chan',
      identifier: '+855 12 345 678',
      phone: '+855 12 345 678',
      password: 'Password123!',
      agreedToTerms: true,
      verificationChannel: OtpChannel.sms,
    );
    final json = smsRegister.toJson();
    expect(json.containsKey('email'), isFalse);
    expect(json['phone'], '85512345678');
    expect(json['verificationChannel'], 'SMS');
  });

  test(
    'AuthApiClient parses SMS OTP responses and strict phoneVerified boolean',
    () {
      final regDispatch = AuthApiClient.parseOtpDispatchResponse(
        statusCode: 200,
        body: {
          'data': {
            'registrationId': 'reg-sms-1',
            'email': 'sokha@smartrobor.com',
            'phone': '85512345678',
            'channel': 'SMS',
            'expiresInSeconds': 180,
            'resendCooldownSeconds': 30,
          },
        },
      );
      expect(regDispatch.success, isTrue);
      expect(regDispatch.channel, OtpChannel.sms);
      expect(regDispatch.phone, '85512345678');
      expect(regDispatch.messageKey, 'verification_sms_register_banner_body');

      final resetDispatch = AuthApiClient.parsePasswordResetDispatchResponse(
        statusCode: 200,
        body: {
          'data': {
            'resetId': 'reset-sms-1',
            'email': null,
            'phone': '85512345678',
            'channel': 'SMS',
            'expiresInSeconds': 180,
            'resendCooldownSeconds': 30,
          },
        },
      );
      expect(resetDispatch.success, isTrue);
      expect(resetDispatch.channel, OtpChannel.sms);
      expect(resetDispatch.phone, '85512345678');

      final validProfile = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {
          'data': {
            'id': '550e8400-e29b-41d4-a716-446655440000',
            'email': 'sokha@smartrobor.com',
            'fullName': 'Sokha Chan',
            'phone': '85512345678',
            'phoneVerified': true,
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'languagePreference': 'km',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
      );
      expect(validProfile.isSuccess, isTrue);
      expect(validProfile.profile?.phoneVerified, isTrue);

      final invalidPhoneVerified = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {
          'data': {
            'id': '550e8400-e29b-41d4-a716-446655440000',
            'email': 'sokha@smartrobor.com',
            'fullName': 'Sokha Chan',
            'phone': '85512345678',
            'phoneVerified': 'true',
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'languagePreference': 'km',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
      );
      expect(invalidPhoneVerified.status, ProfileFetchStatus.malformedResponse);
    },
  );
}
