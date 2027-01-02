import 'package:flutter_test/flutter_test.dart';
import 'package:mobile_app/core/services/auth_session_service.dart';
import 'package:mobile_app/core/validation/email_validator.dart';
import 'package:mobile_app/features/auth/models/forgot_password_models.dart';
import 'package:mobile_app/features/auth/models/login_request_model.dart';
import 'package:mobile_app/features/auth/models/register_request_model.dart';
import 'package:mobile_app/features/auth/services/auth_api_client.dart';

const String _validUuid = '550e8400-e29b-41d4-a716-446655440000';

Map<String, dynamic> _validUserJson({
  Object? id = _validUuid,
  Object? email = 'sokha@smartrobor.com',
  Object? fullName = 'Sokha Chan',
  Object? phone = '012345678',
  Object? role = 'ENTREPRENEUR',
  Object? accountStatus = 'ACTIVE',
  Object? languagePreference = 'km',
  Object? createdAt = '2026-12-31T08:00:00Z',
}) {
  return {
    'id': id,
    'email': email,
    'fullName': fullName,
    'phone': phone,
    'role': role,
    'accountStatus': accountStatus,
    'languagePreference': languagePreference,
    'createdAt': createdAt,
  };
}

void main() {
  test('LoginRequestModel trims email and keeps raw password untrimmed', () {
    const request = LoginRequestModel(
      identifier: '  owner@smartrobor.com  ',
      password: '  Pass 1234  ',
      rememberMe: true,
    );

    final json = request.toJson();
    expect(json['email'], 'owner@smartrobor.com');
    expect(json['password'], '  Pass 1234  ');
  });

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
    expect(json['phone'], '85512345678');
    expect(json['languagePreference'], 'km');
  });

  test(
    'RegisterRequestModel serializes phone-only SMS signup without email',
    () {
      const request = RegisterRequestModel(
        fullName: '  Sokha SMS  ',
        identifier: '+855 12 345 678',
        phone: '+855 12 345 678',
        password: '  Pass1234  ',
        agreedToTerms: true,
        languagePreference: 'km',
        verificationChannel: OtpChannel.sms,
      );

      final json = request.toJson();
      expect(json.containsKey('email'), isFalse);
      expect(json['phone'], '85512345678');
      expect(json['verificationChannel'], 'SMS');
      expect(json['password'], '  Pass1234  ');
    },
  );

  test(
    'UserProfileModel accepts verified phone-only user and rejects unverified null email',
    () {
      final validPhoneOnly = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {
          'data': {
            'id': _validUuid,
            'email': null,
            'fullName': 'Sokha Phone',
            'phone': '85512345678',
            'phoneVerified': true,
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'languagePreference': 'km',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
      );
      expect(validPhoneOnly.isSuccess, isTrue);
      expect(validPhoneOnly.profile?.email, isNull);
      expect(validPhoneOnly.profile?.phoneVerified, isTrue);
      expect(validPhoneOnly.profile?.primaryIdentifier, '85512345678');

      final unverifiedPhoneOnly = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {
          'data': {
            'id': _validUuid,
            'email': null,
            'fullName': 'Unverified Phone',
            'phone': '85512345678',
            'phoneVerified': false,
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'languagePreference': 'km',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
      );
      expect(unverifiedPhoneOnly.status, ProfileFetchStatus.malformedResponse);

      final invalidPhoneOnly = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {
          'data': {
            'id': _validUuid,
            'email': null,
            'fullName': 'Bad Phone',
            'phone': '12345',
            'phoneVerified': true,
            'role': 'ENTREPRENEUR',
            'accountStatus': 'ACTIVE',
            'languagePreference': 'km',
            'createdAt': '2026-12-31T08:00:00Z',
          },
        },
      );
      expect(invalidPhoneOnly.status, ProfileFetchStatus.malformedResponse);
    },
  );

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
          'user': _validUserJson(),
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

      final profileResult = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {'data': (body['data'] as Map<String, dynamic>)['user']},
      );
      expect(profileResult.isSuccess, isTrue);
      expect(profileResult.status, ProfileFetchStatus.success);
      expect(profileResult.profile?.fullName, 'Sokha Chan');
      expect(
        profileResult.profile?.createdAt,
        DateTime.parse('2026-12-31T08:00:00Z'),
      );
    },
  );

  test(
    'parseProfileResponse validates UserProfileResponse types, enums, and nullability strictly',
    () {
      final validUser = _validUserJson;

      // All supported backend roles and statuses pass.
      for (final role in ['ENTREPRENEUR', 'PROVIDER', 'ADMIN']) {
        for (final status in ['ACTIVE', 'SUSPENDED']) {
          final res = AuthApiClient.parseProfileResponse(
            statusCode: 200,
            body: {'data': validUser(role: role, accountStatus: status)},
          );
          expect(res.isSuccess, isTrue, reason: '$role / $status');
          expect(res.profile?.role, role);
          expect(res.profile?.accountStatus, status);
        }
      }

      // Genuinely nullable backend fields (null or omitted) pass.
      final nullOptionals = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {'data': validUser(phone: null, languagePreference: null)},
      );
      expect(nullOptionals.isSuccess, isTrue);
      expect(nullOptionals.profile?.phone, isNull);
      expect(nullOptionals.profile?.languagePreference, isNull);

      final omittedOptionals = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {
          'data': validUser()
            ..remove('phone')
            ..remove('languagePreference'),
        },
      );
      expect(omittedOptionals.isSuccess, isTrue);
      expect(omittedOptionals.profile?.phone, isNull);
      expect(omittedOptionals.profile?.languagePreference, isNull);

      // Invalid payloads must return malformedResponse without default role/status.
      final invalidCases = <String, Map<String, dynamic>>{
        'boolean id and list email': {'id': false, 'email': []},
        'id and email only': {'id': 'u-1', 'email': 'sokha@smartrobor.com'},
        'missing id': validUser()..remove('id'),
        'missing email': validUser()..remove('email'),
        'missing fullName': validUser()..remove('fullName'),
        'missing role': validUser()..remove('role'),
        'missing accountStatus': validUser()..remove('accountStatus'),
        'missing createdAt': validUser()..remove('createdAt'),
        'boolean id': validUser(id: false),
        'list email': validUser(email: ['a@b.com']),
        'map email': validUser(email: {'value': 'a@b.com'}),
        'int fullName': validUser(fullName: 123),
        'boolean phone': validUser(phone: true),
        'list languagePreference': validUser(languagePreference: ['km']),
        'blank id': validUser(id: '   '),
        'blank email': validUser(email: ''),
        'blank fullName': validUser(fullName: ' \t '),
        'blank role': validUser(role: ''),
        'blank accountStatus': validUser(accountStatus: '   '),
        'blank createdAt': validUser(createdAt: ''),
        'invalid role enum': validUser(role: 'SUPERADMIN'),
        'lowercase role enum': validUser(role: 'entrepreneur'),
        'invalid accountStatus enum': validUser(accountStatus: 'DELETED'),
        'lowercase accountStatus enum': validUser(accountStatus: 'active'),
        'unsupported language': validUser(languagePreference: 'fr'),
        'empty language': validUser(languagePreference: ''),
        'invalid createdAt bool': validUser(createdAt: false),
        'invalid createdAt string': validUser(createdAt: 'not-a-date'),
      };

      for (final entry in invalidCases.entries) {
        final result = AuthApiClient.parseProfileResponse(
          statusCode: 200,
          body: {'data': entry.value},
        );
        expect(
          result.status,
          ProfileFetchStatus.malformedResponse,
          reason: entry.key,
        );
        expect(result.isSuccess, isFalse, reason: entry.key);
        expect(result.profile, isNull, reason: entry.key);
        expect(
          result.messageKey,
          'auth_error_unexpected_response',
          reason: entry.key,
        );
      }

      // Shared session callers (Login & Registration OTP) also reject malformed users/tokens.
      final malformedSessionBody = {
        'data': {
          'accessToken': 'jwt-abc',
          'tokenType': 'Bearer',
          'expiresInMs': 86400000,
          'user': {'id': false, 'email': []},
        },
      };
      final badLogin = AuthApiClient.parseAuthSessionResponse(
        statusCode: 200,
        body: malformedSessionBody,
      );
      expect(badLogin.success, isFalse);
      expect(badLogin.messageKey, 'auth_error_unexpected_response');

      final badOtp = AuthApiClient.parseVerifyOtpResponse(
        statusCode: 201,
        body: malformedSessionBody,
      );
      expect(badOtp.success, isFalse);
      expect(badOtp.messageKey, 'auth_error_unexpected_response');

      final badToken = AuthApiClient.parseAuthSessionResponse(
        statusCode: 200,
        body: {
          'data': {
            'accessToken': 123,
            'tokenType': 'Bearer',
            'expiresInMs': 86400000,
            'user': validUser(),
          },
        },
      );
      expect(badToken.success, isFalse);
      expect(badToken.messageKey, 'auth_error_unexpected_response');
    },
  );

  test(
    'Login and Registration OTP strictly enforce Bearer tokenType, accessToken, and expiresInMs',
    () {
      Map<String, dynamic> authBody({
        bool includeTokenType = true,
        Object? tokenType = 'Bearer',
        bool includeAccessToken = true,
        Object? accessToken = 'jwt-abc',
        bool includeExpires = true,
        Object? expiresInMs = 86400000,
      }) {
        final data = <String, dynamic>{'user': _validUserJson()};
        if (includeTokenType) data['tokenType'] = tokenType;
        if (includeAccessToken) data['accessToken'] = accessToken;
        if (includeExpires) data['expiresInMs'] = expiresInMs;
        return {'data': data};
      }

      // Valid Bearer passes both Login and Registration OTP paths.
      final validLogin = AuthApiClient.parseAuthSessionResponse(
        statusCode: 200,
        body: authBody(),
      );
      expect(validLogin.success, isTrue);
      expect(validLogin.session?.tokenType, 'Bearer');

      final validOtp = AuthApiClient.parseVerifyOtpResponse(
        statusCode: 201,
        body: authBody(),
      );
      expect(validOtp.success, isTrue);
      expect(validOtp.session?.tokenType, 'Bearer');

      final invalidAuthCases = <String, Map<String, dynamic>>{
        'Basic scheme': authBody(tokenType: 'Basic'),
        'Digest scheme': authBody(tokenType: 'Digest'),
        'Token scheme': authBody(tokenType: 'Token'),
        'JWT scheme': authBody(tokenType: 'JWT'),
        'missing tokenType': authBody(includeTokenType: false),
        'null tokenType': authBody(tokenType: null),
        'empty tokenType': authBody(tokenType: ''),
        'blank tokenType': authBody(tokenType: '   '),
        'bool tokenType': authBody(tokenType: true),
        'list tokenType': authBody(tokenType: ['Bearer']),
        'map tokenType': authBody(tokenType: {'value': 'Bearer'}),
        'lowercase bearer': authBody(tokenType: 'bearer'),
        'uppercase BEARER': authBody(tokenType: 'BEARER'),
        'leading space Bearer': authBody(tokenType: ' Bearer'),
        'trailing space Bearer': authBody(tokenType: 'Bearer '),
        'surrounding space Bearer': authBody(tokenType: ' Bearer '),
        'missing accessToken': authBody(includeAccessToken: false),
        'null accessToken': authBody(accessToken: null),
        'empty accessToken': authBody(accessToken: ''),
        'blank accessToken': authBody(accessToken: '   '),
        'accessToken with space': authBody(accessToken: 'jwt part'),
        'accessToken with leading space': authBody(accessToken: ' jwt'),
        'int accessToken': authBody(accessToken: 12345),
        'missing expiresInMs': authBody(includeExpires: false),
        'null expiresInMs': authBody(expiresInMs: null),
        'zero expiresInMs': authBody(expiresInMs: 0),
        'negative expiresInMs': authBody(expiresInMs: -500),
        'string expiresInMs': authBody(expiresInMs: '86400000'),
        'double expiresInMs': authBody(expiresInMs: 12.5),
      };

      for (final entry in invalidAuthCases.entries) {
        final loginRes = AuthApiClient.parseAuthSessionResponse(
          statusCode: 200,
          body: entry.value,
        );
        expect(loginRes.success, isFalse, reason: 'login: ${entry.key}');
        expect(loginRes.session, isNull, reason: 'login: ${entry.key}');
        expect(
          loginRes.messageKey,
          'auth_error_unexpected_response',
          reason: 'login: ${entry.key}',
        );

        final otpRes = AuthApiClient.parseVerifyOtpResponse(
          statusCode: 201,
          body: entry.value,
        );
        expect(otpRes.success, isFalse, reason: 'otp: ${entry.key}');
        expect(otpRes.session, isNull, reason: 'otp: ${entry.key}');
        expect(
          otpRes.messageKey,
          'auth_error_unexpected_response',
          reason: 'otp: ${entry.key}',
        );
      }
    },
  );

  test(
    'UserProfileModel strictly validates UUID, email, and ISO-8601 Instant formats',
    () {
      // Valid formats matching backend Java UUID, @Email, and Instant serialization.
      final validProfiles = <String, Map<String, dynamic>>{
        'canonical lowercase UUID': _validUserJson(),
        'canonical uppercase UUID': _validUserJson(
          id: '550E8400-E29B-41D4-A716-446655440000',
        ),
        'non-v4 UUID version allowed': _validUserJson(
          id: '6ba7b810-9dad-11d1-80b4-00c04fd430c8',
        ),
        'complex valid email': _validUserJson(
          email: 'first.last+tag@sub.smart-robor.com.kh',
        ),
        '1-digit fractional second': _validUserJson(
          createdAt: '2027-01-02T03:04:05.5Z',
        ),
        '3-digit fractional second': _validUserJson(
          createdAt: '2027-01-02T03:04:05.123Z',
        ),
        '6-digit fractional second': _validUserJson(
          createdAt: '2027-01-02T03:04:05.123456Z',
        ),
        '9-digit nanosecond Instant': _validUserJson(
          createdAt: '2027-01-02T03:04:05.123456789Z',
        ),
        'positive offset +07:00': _validUserJson(
          createdAt: '2027-01-02T07:00:00+07:00',
        ),
        'negative offset -05:00': _validUserJson(
          createdAt: '2027-01-02T07:00:00-05:00',
        ),
        'leap year 2028-02-29': _validUserJson(
          createdAt: '2028-02-29T12:30:45Z',
        ),
        'century leap year 2000-02-29': _validUserJson(
          createdAt: '2000-02-29T00:00:00Z',
        ),
        'nullable backend fields': _validUserJson(
          phone: null,
          languagePreference: null,
        ),
      };

      for (final entry in validProfiles.entries) {
        final res = AuthApiClient.parseProfileResponse(
          statusCode: 200,
          body: {'data': entry.value},
        );
        expect(res.isSuccess, isTrue, reason: entry.key);
        expect(res.profile?.createdAt?.isUtc, isTrue, reason: entry.key);
      }

      // Invalid formats including Codex review 3 probes.
      final invalidFormatCases = <String, Map<String, dynamic>>{
        'not-a-uuid': _validUserJson(id: 'not-a-uuid'),
        'legacy uuid-1': _validUserJson(id: 'uuid-1'),
        'UUID missing hyphens': _validUserJson(
          id: '550e8400e29b41d4a716446655440000',
        ),
        'UUID non-hex char': _validUserJson(
          id: '550e8400-e29b-41d4-a716-44665544000g',
        ),
        'UUID surrounding space': _validUserJson(id: ' $_validUuid '),
        'empty UUID': _validUserJson(id: ''),
        'int UUID': _validUserJson(id: 123),
        'bool UUID': _validUserJson(id: false),
        'not-an-email': _validUserJson(email: 'not-an-email'),
        'missing domain': _validUserJson(email: 'owner@'),
        'missing local part': _validUserJson(email: '@smartrobor.com'),
        'missing TLD': _validUserJson(email: 'owner@smartrobor'),
        'double dot domain': _validUserJson(email: 'owner@smartrobor..com'),
        'double dot local': _validUserJson(email: 'own..er@smartrobor.com'),
        'email surrounding space': _validUserJson(
          email: ' owner@smartrobor.com ',
        ),
        'Feb 30 normalized trap': _validUserJson(
          createdAt: '2027-02-30T00:00:00Z',
        ),
        'Feb 29 non-leap year': _validUserJson(
          createdAt: '2027-02-29T00:00:00Z',
        ),
        'Feb 29 century non-leap 2100': _validUserJson(
          createdAt: '2100-02-29T00:00:00Z',
        ),
        'April 31': _validUserJson(createdAt: '2027-04-31T00:00:00Z'),
        'month 13': _validUserJson(createdAt: '2027-13-01T00:00:00Z'),
        'month 00': _validUserJson(createdAt: '2027-00-10T00:00:00Z'),
        'day 00': _validUserJson(createdAt: '2027-01-00T00:00:00Z'),
        'hour 24': _validUserJson(createdAt: '2027-01-02T24:00:00Z'),
        'hour 25': _validUserJson(createdAt: '2027-01-02T25:00:00Z'),
        'minute 60': _validUserJson(createdAt: '2027-01-02T12:60:00Z'),
        'second 60': _validUserJson(createdAt: '2027-01-02T12:00:60Z'),
        'date-only string': _validUserJson(createdAt: '2027-01-02'),
        'missing timezone': _validUserJson(createdAt: '2027-01-02T00:00:00'),
        'space separator instead of T': _validUserJson(
          createdAt: '2027-01-02 00:00:00Z',
        ),
        'trailing dot fraction': _validUserJson(
          createdAt: '2027-01-02T00:00:00.Z',
        ),
        '10-digit fraction': _validUserJson(
          createdAt: '2027-01-02T00:00:00.1234567890Z',
        ),
        'invalid offset +25:00': _validUserJson(
          createdAt: '2027-01-02T00:00:00+25:00',
        ),
        'invalid offset +18:30': _validUserJson(
          createdAt: '2027-01-02T00:00:00+18:30',
        ),
        'not-a-date': _validUserJson(createdAt: 'not-a-date'),
      };

      for (final entry in invalidFormatCases.entries) {
        final profileRes = AuthApiClient.parseProfileResponse(
          statusCode: 200,
          body: {'data': entry.value},
        );
        expect(
          profileRes.status,
          ProfileFetchStatus.malformedResponse,
          reason: 'profile: ${entry.key}',
        );
        expect(profileRes.profile, isNull, reason: 'profile: ${entry.key}');

        final sessionBody = {
          'data': {
            'accessToken': 'jwt-abc',
            'tokenType': 'Bearer',
            'expiresInMs': 86400000,
            'user': entry.value,
          },
        };
        expect(
          AuthApiClient.parseAuthSessionResponse(
            statusCode: 200,
            body: sessionBody,
          ).success,
          isFalse,
          reason: 'login: ${entry.key}',
        );
        expect(
          AuthApiClient.parseVerifyOtpResponse(
            statusCode: 201,
            body: sessionBody,
          ).success,
          isFalse,
          reason: 'otp: ${entry.key}',
        );
      }
    },
  );

  test(
    'AuthSessionService.saveSession rejects invalid tokenType without mutating active session',
    () {
      final service = AuthSessionService();
      final validUser = UserProfileModel(
        id: _validUuid,
        email: 'owner@smartrobor.com',
        fullName: 'Owner Valid',
        role: 'ENTREPRENEUR',
        accountStatus: 'ACTIVE',
        languagePreference: 'en',
        createdAt: DateTime.utc(2026, 12, 31, 8, 0, 0),
      );
      service.saveSession(
        AuthSessionModel(
          accessToken: 'jwt-valid',
          tokenType: 'Bearer',
          expiresInMs: 86400000,
          user: validUser,
        ),
      );
      final epochBefore = service.sessionEpoch;

      expect(
        () => service.saveSession(
          AuthSessionModel(
            accessToken: 'jwt-basic',
            tokenType: 'Basic',
            expiresInMs: 86400000,
            user: validUser,
          ),
        ),
        throwsFormatException,
      );
      expect(service.sessionEpoch, epochBefore);
      expect(service.authorizationHeader, 'Bearer jwt-valid');
      expect(service.currentUser.value?.fullName, 'Owner Valid');
    },
  );

  test(
    'EmailValidator matches backend Hibernate Validator compatibility fixtures',
    () {
      final local64 = '${'a' * 64}@example.com';
      final local65 = '${'a' * 65}@example.com';
      final label63 = 'user@${'a' * 63}.com';
      final label64 = 'user@${'a' * 64}.com';
      final total255 =
          '${'a' * 64}@${'b' * 60}.${'c' * 60}.${'d' * 60}.efg.com';
      final total256 =
          '${'a' * 64}@${'b' * 60}.${'c' * 60}.${'d' * 60}.efgh.com';

      expect(total255.length, 255);
      expect(total256.length, 256);

      const sharedValid = [
        "o'connor@example.com",
        'sample+1@example.com',
        'first.last@example.com',
        'user_name@example.com',
        'user@example.co.uk',
        'owner@smartrobor.test',
        "user!#\$%&'*+-/=?^_`{|}~@example.com",
      ];
      for (final email in [...sharedValid, local64, label63, total255]) {
        expect(EmailValidator.isValid(email), isTrue, reason: 'valid: $email');
        final profileRes = AuthApiClient.parseProfileResponse(
          statusCode: 200,
          body: {'data': _validUserJson(email: email)},
        );
        expect(profileRes.isSuccess, isTrue, reason: 'profile: $email');
        final sessionBody = {
          'data': {
            'accessToken': 'jwt-abc',
            'tokenType': 'Bearer',
            'expiresInMs': 86400000,
            'user': _validUserJson(email: email),
          },
        };
        expect(
          AuthApiClient.parseAuthSessionResponse(
            statusCode: 200,
            body: sessionBody,
          ).success,
          isTrue,
          reason: 'login: $email',
        );
        expect(
          AuthApiClient.parseVerifyOtpResponse(
            statusCode: 201,
            body: sessionBody,
          ).success,
          isTrue,
          reason: 'otp: $email',
        );
      }

      const sharedInvalid = [
        '',
        '   ',
        'plainaddress',
        '@example.com',
        'user@',
        'a@b@example.com',
        '.user@example.com',
        'user.@example.com',
        'user..name@example.com',
        'user@.example.com',
        'user@example.com.',
        'user@example..com',
        'user@-example.com',
        'user@example-.com',
        'user name@example.com',
        ' user@example.com ',
        '012345678',
        '+855 12 345 678',
      ];
      for (final email in [...sharedInvalid, local65, total256, label64]) {
        expect(
          EmailValidator.isValid(email),
          isFalse,
          reason: 'invalid: $email',
        );
        final profileRes = AuthApiClient.parseProfileResponse(
          statusCode: 200,
          body: {'data': _validUserJson(email: email)},
        );
        expect(
          profileRes.status,
          ProfileFetchStatus.malformedResponse,
          reason: 'profile: $email',
        );
      }

      // Intentionally stricter client-side rejections than Hibernate @Email.
      const intentionalClientRejections = [
        'user@localhost',
        '"quoted local"@example.com',
        'user@[127.0.0.1]',
        'user@example.c',
      ];
      for (final email in intentionalClientRejections) {
        expect(
          EmailValidator.isValid(email),
          isFalse,
          reason: 'client-strict: $email',
        );
      }
    },
  );

  test(
    'parseProfileResponse distinguishes 401, 403, 5xx, network, timeout, and malformed 200',
    () {
      final unauthorized = AuthApiClient.parseProfileResponse(
        statusCode: 401,
        body: {'status': 401, 'message': 'Authentication required'},
      );
      expect(unauthorized.isUnauthorized, isTrue);
      expect(unauthorized.statusCode, 401);
      expect(unauthorized.messageKey, 'auth_error_session_expired');
      expect(unauthorized.serverMessage, 'Authentication required');

      final forbidden = AuthApiClient.parseProfileResponse(
        statusCode: 403,
        body: {'status': 403, 'message': 'Account suspended'},
      );
      expect(forbidden.status, ProfileFetchStatus.forbidden);
      expect(forbidden.isUnauthorized, isFalse);

      final serverError = AuthApiClient.parseProfileResponse(
        statusCode: 500,
        body: {'status': 500, 'message': 'Internal error'},
      );
      expect(serverError.status, ProfileFetchStatus.serverError);
      expect(serverError.statusCode, 500);
      expect(serverError.isUnauthorized, isFalse);

      final unavailable = AuthApiClient.parseProfileResponse(
        statusCode: 503,
        body: {'status': 503, 'message': 'Temporarily unavailable'},
      );
      expect(unavailable.status, ProfileFetchStatus.serverError);
      expect(unavailable.messageKey, 'auth_error_service_unavailable');

      final offline = AuthApiClient.parseProfileResponse(
        statusCode: null,
        body: null,
        hasConnectionError: true,
      );
      expect(offline.status, ProfileFetchStatus.networkError);
      expect(offline.messageKey, 'auth_error_network');

      final timeout = AuthApiClient.parseProfileResponse(
        statusCode: null,
        body: null,
        hasConnectionError: true,
        isTimeout: true,
      );
      expect(timeout.status, ProfileFetchStatus.timeout);
      expect(timeout.messageKey, 'auth_error_timeout');

      final malformedMissingData = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {'message': 'ok'},
      );
      expect(malformedMissingData.status, ProfileFetchStatus.malformedResponse);
      expect(malformedMissingData.isSuccess, isFalse);

      final malformedMissingFields = AuthApiClient.parseProfileResponse(
        statusCode: 200,
        body: {
          'data': {'id': '', 'email': 'owner@smartrobor.com'},
        },
      );
      expect(
        malformedMissingFields.status,
        ProfileFetchStatus.malformedResponse,
      );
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
