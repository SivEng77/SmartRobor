import '../models/forgot_password_models.dart';
import '../models/login_request_model.dart';
import '../models/register_request_model.dart';
import '../services/auth_api_client.dart';

/// Auth repository (real backend API; social login mocked).
class LoginRepository {
  LoginRepository({AuthApiClient? apiClient})
    : _apiClient = apiClient ?? AuthApiClient();

  final AuthApiClient _apiClient;

  /// Demo OTP for test fakes.
  static const String demoOtpCode = '123456';

  Future<LoginResult> login(LoginRequestModel request) {
    return _apiClient.login(request);
  }

  Future<LoginResult> requestRegistrationOtp(RegisterRequestModel request) {
    return _apiClient.requestRegistrationOtp(request);
  }

  Future<LoginResult> resendRegistrationOtp({
    required String registrationId,
    required String email,
  }) {
    return _apiClient.resendRegistrationOtp(
      registrationId: registrationId,
      email: email,
    );
  }

  Future<OtpVerificationResult> verifyRegistrationOtp({
    required String registrationId,
    required String email,
    required String code,
  }) {
    return _apiClient.verifyRegistrationOtp(
      registrationId: registrationId,
      email: email,
      code: code,
    );
  }

  Future<ProfileFetchResult> getCurrentUser(String authorizationHeader) {
    return _apiClient.getCurrentUser(authorizationHeader);
  }

  Future<LoginResult> register(RegisterRequestModel request) {
    return requestRegistrationOtp(request);
  }

  Future<LoginResult> requestPasswordResetCode(
    String destination, {
    String? languagePreference,
  }) {
    return _apiClient.requestPasswordResetOtp(
      email: destination,
      languagePreference: languagePreference,
    );
  }

  Future<LoginResult> resendPasswordResetCode({
    required String resetId,
    required String email,
  }) {
    return _apiClient.resendPasswordResetOtp(resetId: resetId, email: email);
  }

  Future<OtpVerificationResult> verifyResetCode({
    required String resetId,
    required String destination,
    required String code,
  }) {
    return _apiClient.verifyPasswordResetOtp(
      resetId: resetId,
      email: destination,
      code: code,
    );
  }

  Future<OtpVerificationResult> resetPassword({
    required String resetId,
    required String destination,
    required String resetToken,
    required String newPassword,
  }) {
    return _apiClient.confirmPasswordReset(
      resetId: resetId,
      email: destination,
      resetToken: resetToken,
      newPassword: newPassword,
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
