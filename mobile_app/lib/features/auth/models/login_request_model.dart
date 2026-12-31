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
}

/// Supported social authentication providers on the login screen.
enum SocialAuthProvider { google, telegram }

/// Result returned by [LoginRepository] authentication calls.
class LoginResult {
  const LoginResult({
    required this.success,
    required this.messageKey,
    this.userId,
  });

  final bool success;
  final String messageKey;
  final String? userId;
}
