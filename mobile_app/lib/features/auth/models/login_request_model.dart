import '../../../core/validation/email_validator.dart';
import '../../../core/validation/phone_validator.dart';
import 'forgot_password_models.dart';

/// Authenticated user profile matching backend `UserProfileResponse`.
class UserProfileModel {
  const UserProfileModel({
    required this.id,
    this.email,
    required this.fullName,
    required this.role,
    required this.accountStatus,
    this.languagePreference,
    this.phone,
    this.phoneVerified = false,
    this.createdAt,
  });

  static const Set<String> supportedRoles = {
    'ENTREPRENEUR',
    'PROVIDER',
    'ADMIN',
  };
  static const Set<String> supportedAccountStatuses = {'ACTIVE', 'SUSPENDED'};
  static const Set<String> supportedLanguages = {'km', 'en'};

  static const int maxEmailLength = EmailValidator.maxTotalLength;

  // Match canonical java.util.UUID string format without restricting UUID version.
  static final RegExp _uuidPattern = RegExp(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
  );

  // Match Java Instant ISO-8601 serialization requiring date, time, and timezone offset.
  static final RegExp _instantPattern = RegExp(
    r'^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|([+-])(\d{2}):(\d{2}))$',
  );

  static bool isValidEmail(String value) => EmailValidator.isValid(value);

  final String id;
  final String? email;
  final String fullName;
  final String? phone;
  final bool phoneVerified;
  final String role;
  final String accountStatus;
  final String? languagePreference;
  final DateTime? createdAt;

  String get primaryIdentifier =>
      (email != null && email!.isNotEmpty) ? email! : (phone ?? '');

  // Enforce exact backend types, enums, UUID, email, and Instant formats;
  // throw FormatException instead of coercing invalid JSON or inventing defaults.
  factory UserProfileModel.fromJson(Map<String, dynamic> json) {
    final idRaw = _requireExactString(json, 'id');
    if (!_uuidPattern.hasMatch(idRaw)) {
      throw const FormatException('Invalid UUID for "id" in profile response.');
    }

    final emailRaw = _parseOptionalEmail(json);

    final fullName = _requireNonBlankString(json, 'fullName');
    final role = _requireExactString(json, 'role');
    if (!supportedRoles.contains(role)) {
      throw const FormatException('Unsupported user role in profile response.');
    }

    final accountStatus = _requireExactString(json, 'accountStatus');
    if (!supportedAccountStatuses.contains(accountStatus)) {
      throw const FormatException(
        'Unsupported accountStatus in profile response.',
      );
    }

    final createdAt = _parseStrictInstant(json, 'createdAt');
    final phone = _parseOptionalString(json, 'phone');
    final phoneVerifiedRaw = json['phoneVerified'];
    if (phoneVerifiedRaw != null && phoneVerifiedRaw is! bool) {
      throw const FormatException(
        'Expected bool or null for "phoneVerified" in profile response.',
      );
    }
    final phoneVerified = phoneVerifiedRaw == true;
    // Mirror V5 chk_users_has_contact_identity: missing email is valid only for verified phones.
    if (emailRaw == null &&
        (phone == null || !PhoneValidator.isValid(phone) || !phoneVerified)) {
      throw const FormatException(
        'Profile must include a valid email or verified phone.',
      );
    }
    final languagePreference = _parseOptionalLanguage(json);

    return UserProfileModel(
      id: idRaw,
      email: emailRaw,
      fullName: fullName,
      phone: phone,
      phoneVerified: phoneVerified,
      role: role,
      accountStatus: accountStatus,
      languagePreference: languagePreference,
      createdAt: createdAt,
    );
  }

  static String? _parseOptionalEmail(Map<String, dynamic> json) {
    final raw = json['email'];
    if (raw == null) {
      return null;
    }
    if (raw is! String || raw.isEmpty) {
      throw const FormatException(
        'Expected non-empty string or null for "email" in profile response.',
      );
    }
    if (raw != raw.trim() || !isValidEmail(raw)) {
      throw const FormatException('Invalid email in profile response.');
    }
    return raw;
  }

  static String _requireExactString(Map<String, dynamic> json, String key) {
    final raw = json[key];
    if (raw is! String) {
      throw FormatException('Expected string for "$key" in profile response.');
    }
    if (raw.isEmpty) {
      throw FormatException(
        'Field "$key" cannot be empty in profile response.',
      );
    }
    return raw;
  }

  static String _requireNonBlankString(Map<String, dynamic> json, String key) {
    final raw = json[key];
    if (raw is! String) {
      throw FormatException('Expected string for "$key" in profile response.');
    }
    final trimmed = raw.trim();
    if (trimmed.isEmpty) {
      throw FormatException(
        'Field "$key" cannot be blank in profile response.',
      );
    }
    return trimmed;
  }

  // Dart DateTime.tryParse silently normalizes invalid calendar dates such as
  // 2027-02-30 into 2027-03-02, so validate every field and leap year explicitly.
  static DateTime _parseStrictInstant(Map<String, dynamic> json, String key) {
    final raw = _requireExactString(json, key);
    final match = _instantPattern.firstMatch(raw);
    if (match == null) {
      throw FormatException('Invalid ISO-8601 Instant for "$key".');
    }

    final year = int.parse(match.group(1)!);
    final month = int.parse(match.group(2)!);
    final day = int.parse(match.group(3)!);
    final hour = int.parse(match.group(4)!);
    final minute = int.parse(match.group(5)!);
    final second = int.parse(match.group(6)!);
    final tz = match.group(8)!;

    if (month < 1 || month > 12) {
      throw FormatException('Invalid month in "$key".');
    }
    if (day < 1 || day > _daysInMonth(year, month)) {
      throw FormatException('Invalid calendar day in "$key".');
    }
    if (hour > 23 || minute > 59 || second > 59) {
      throw FormatException('Invalid time component in "$key".');
    }
    if (tz != 'Z') {
      final offsetHour = int.parse(match.group(10)!);
      final offsetMinute = int.parse(match.group(11)!);
      if (offsetHour > 18 ||
          offsetMinute > 59 ||
          (offsetHour == 18 && offsetMinute != 0)) {
        throw FormatException('Invalid timezone offset in "$key".');
      }
    }

    final parsed = DateTime.tryParse(raw);
    if (parsed == null) {
      throw FormatException('Could not parse "$key" as Instant.');
    }
    return parsed.toUtc();
  }

  static int _daysInMonth(int year, int month) {
    switch (month) {
      case 2:
        final isLeapYear =
            year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
        return isLeapYear ? 29 : 28;
      case 4:
      case 6:
      case 9:
      case 11:
        return 30;
      default:
        return 31;
    }
  }

  static String? _parseOptionalString(Map<String, dynamic> json, String key) {
    final raw = json[key];
    if (raw == null) {
      return null;
    }
    if (raw is! String) {
      throw FormatException(
        'Expected string or null for "$key" in profile response.',
      );
    }
    final trimmed = raw.trim();
    return trimmed.isEmpty ? null : trimmed;
  }

  static String? _parseOptionalLanguage(Map<String, dynamic> json) {
    final raw = json['languagePreference'];
    if (raw == null) {
      return null;
    }
    if (raw is! String) {
      throw const FormatException(
        'Expected string or null for "languagePreference" in profile response.',
      );
    }
    if (!supportedLanguages.contains(raw)) {
      throw const FormatException(
        'Unsupported languagePreference in profile response.',
      );
    }
    return raw;
  }
}

/// JWT session from login or OTP verify matching backend `AuthResponse`.
class AuthSessionModel {
  const AuthSessionModel({
    required this.accessToken,
    required this.tokenType,
    required this.expiresInMs,
    required this.user,
  });

  // Matches AuthResponse.bearer(...) and JwtAuthenticationFilter.BEARER_PREFIX ("Bearer ").
  static const String expectedTokenType = 'Bearer';
  static final RegExp _whitespacePattern = RegExp(r'\s');

  static bool isValidTokenValue(String token) {
    return token.isNotEmpty && !_whitespacePattern.hasMatch(token);
  }

  final String accessToken;
  final String tokenType;
  final int expiresInMs;
  final UserProfileModel user;

  factory AuthSessionModel.fromJson(Map<String, dynamic> json) {
    final accessTokenRaw = json['accessToken'];
    if (accessTokenRaw is! String || !isValidTokenValue(accessTokenRaw)) {
      throw const FormatException('Invalid accessToken in auth response.');
    }
    // Reject unsupported schemes, wrong case, and surrounding whitespace so
    // only headers accepted by JwtAuthenticationFilter ("Bearer <token>") pass.
    final tokenTypeRaw = json['tokenType'];
    if (tokenTypeRaw is! String || tokenTypeRaw != expectedTokenType) {
      throw const FormatException('Unsupported tokenType in auth response.');
    }
    final expiresRaw = json['expiresInMs'];
    if (expiresRaw is! int || expiresRaw <= 0) {
      throw const FormatException('Invalid expiresInMs in auth response.');
    }
    final userRaw = json['user'];
    if (userRaw is! Map) {
      throw const FormatException('Missing user profile in auth response.');
    }
    return AuthSessionModel(
      accessToken: accessTokenRaw,
      tokenType: tokenTypeRaw,
      expiresInMs: expiresRaw,
      user: UserProfileModel.fromJson(Map<String, dynamic>.from(userRaw)),
    );
  }
}

/// Immutable payload sent when authenticating with email or verified phone.
class LoginRequestModel {
  const LoginRequestModel({
    required this.identifier,
    required this.password,
    required this.rememberMe,
    this.isPhone = false,
  });

  final String identifier;
  final String password;
  final bool rememberMe;
  final bool isPhone;

  Map<String, dynamic> toJson() {
    if (isPhone) {
      return {
        'phone': PhoneValidator.normalize(identifier) ?? identifier.trim(),
        'password': password,
      };
    }
    return {'email': identifier.trim(), 'password': password};
  }
}

/// Outcome category for `GET /api/v1/auth/me` so callers can clear revoked
/// sessions on HTTP 401 while keeping sessions intact on transient failures.
enum ProfileFetchStatus {
  success,
  unauthorized,
  forbidden,
  networkError,
  timeout,
  serverError,
  malformedResponse,
}

/// Structured result returned by `/api/v1/auth/me`.
class ProfileFetchResult {
  const ProfileFetchResult({
    required this.status,
    this.profile,
    this.statusCode,
    this.messageKey,
    this.serverMessage,
  });

  final ProfileFetchStatus status;
  final UserProfileModel? profile;
  final int? statusCode;
  final String? messageKey;
  final String? serverMessage;

  bool get isSuccess => status == ProfileFetchStatus.success && profile != null;
  bool get isUnauthorized => status == ProfileFetchStatus.unauthorized;
}

/// Supported social authentication providers on the login screen.
enum SocialAuthProvider { google, telegram }

/// Result returned by [LoginRepository] authentication calls.
class LoginResult {
  const LoginResult({
    required this.success,
    required this.messageKey,
    this.userId,
    this.phone,
    this.channel,
    this.registrationId,
    this.resetId,
    this.session,
    this.statusCode,
    this.serverMessage,
    this.fieldErrors,
    this.expiresInSeconds,
    this.resendCooldownSeconds,
  });

  final bool success;
  final String messageKey;
  final String? userId;
  final String? phone;
  final OtpChannel? channel;
  final String? registrationId;
  final String? resetId;
  final AuthSessionModel? session;
  final int? statusCode;
  final String? serverMessage;
  final Map<String, String>? fieldErrors;
  final int? expiresInSeconds;
  final int? resendCooldownSeconds;
}
