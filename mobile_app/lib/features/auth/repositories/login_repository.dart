import '../models/forgot_password_models.dart';
import '../models/login_request_model.dart';
import '../models/register_request_model.dart';

/// Data source for auth (login, register, password reset) operations.
/// Swap implementation with the real SmartRobor auth API client once ready.
class LoginRepository {
  /// Demo valid OTP code until the backend password-reset endpoint is wired.
  static const String demoOtpCode = '123456';

  Future<LoginResult> login(LoginRequestModel request) async {
    await Future<void>.delayed(const Duration(milliseconds: 600));
    return LoginResult(
      success: true,
      messageKey: 'login_success_message',
      userId: request.identifier.trim(),
    );
  }

  Future<LoginResult> register(RegisterRequestModel request) async {
    await Future<void>.delayed(const Duration(milliseconds: 600));
    return LoginResult(
      success: true,
      messageKey: 'register_success_message',
      userId: request.identifier.trim(),
    );
  }

  Future<LoginResult> requestPasswordResetCode(String destination) async {
    await Future<void>.delayed(const Duration(milliseconds: 500));
    return LoginResult(
      success: true,
      messageKey: 'verification_banner_body',
      userId: destination.trim(),
    );
  }

  Future<OtpVerificationResult> verifyResetCode({
    required String destination,
    required String code,
  }) async {
    await Future<void>.delayed(const Duration(milliseconds: 350));
    if (code == demoOtpCode) {
      return const OtpVerificationResult(
        success: true,
        messageKey: 'verification_success_message',
      );
    }
    return const OtpVerificationResult(
      success: false,
      messageKey: 'verification_error_wrong_code',
    );
  }

  Future<OtpVerificationResult> resetPassword({
    required String destination,
    required String newPassword,
  }) async {
    await Future<void>.delayed(const Duration(milliseconds: 500));
    return const OtpVerificationResult(
      success: true,
      messageKey: 'password_changed_description',
    );
  }

  Future<LoginResult> loginWithSocial(SocialAuthProvider provider) async {
    await Future<void>.delayed(const Duration(milliseconds: 500));
    return LoginResult(
      success: true,
      messageKey: provider == SocialAuthProvider.google
          ? 'login_google_success'
          : 'login_telegram_success',
    );
  }
}
