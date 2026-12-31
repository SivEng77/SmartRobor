/// Authenticated user profile.
class UserProfileModel {
  const UserProfileModel({
    required this.id,
    required this.email,
    required this.fullName,
    required this.role,
    required this.accountStatus,
    required this.languagePreference,
    this.phone,
  });

  final String id;
  final String email;
  final String fullName;
  final String? phone;
  final String role;
  final String accountStatus;
  final String languagePreference;

  factory UserProfileModel.fromJson(Map<String, dynamic> json) {
    return UserProfileModel(
      id: (json['id'] ?? '').toString(),
      email: (json['email'] ?? '').toString(),
      fullName: (json['fullName'] ?? '').toString(),
      phone: json['phone']?.toString(),
      role: (json['role'] ?? 'ENTREPRENEUR').toString(),
      accountStatus: (json['accountStatus'] ?? 'ACTIVE').toString(),
      languagePreference: (json['languagePreference'] ?? 'km').toString(),
    );
  }
}

/// JWT session from login or OTP verify.
class AuthSessionModel {
  const AuthSessionModel({
    required this.accessToken,
    required this.tokenType,
    required this.expiresInMs,
    required this.user,
  });

  final String accessToken;
  final String tokenType;
  final int expiresInMs;
  final UserProfileModel user;

  factory AuthSessionModel.fromJson(Map<String, dynamic> json) {
    final userRaw = json['user'];
    if (userRaw is! Map) {
      throw const FormatException('Missing user profile in auth response.');
    }
    return AuthSessionModel(
      accessToken: (json['accessToken'] ?? '').toString(),
      tokenType: (json['tokenType'] ?? 'Bearer').toString(),
      expiresInMs: (json['expiresInMs'] is num)
          ? (json['expiresInMs'] as num).toInt()
          : 0,
      user: UserProfileModel.fromJson(Map<String, dynamic>.from(userRaw)),
    );
  }
}

/// Immutable payload sent when authenticating with email or phone number.
class LoginRequestModel {
  const LoginRequestModel({
    required this.identifier,
    required this.password,
    required this.rememberMe,
  });

  final String identifier;
  final String password;
  final bool rememberMe;

  Map<String, dynamic> toJson() => {
    'email': identifier.trim(),
    'password': password,
  };
}

/// Supported social authentication providers on the login screen.
enum SocialAuthProvider { google, telegram }

/// Result returned by [LoginRepository] authentication calls.
class LoginResult {
  const LoginResult({
    required this.success,
    required this.messageKey,
    this.userId,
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
  final String? registrationId;
  final String? resetId;
  final AuthSessionModel? session;
  final int? statusCode;
  final String? serverMessage;
  final Map<String, String>? fieldErrors;
  final int? expiresInSeconds;
  final int? resendCooldownSeconds;
}
