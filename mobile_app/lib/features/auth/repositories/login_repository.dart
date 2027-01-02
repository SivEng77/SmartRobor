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
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
  }) {
    return _apiClient.resendRegistrationOtp(
      registrationId: registrationId,
      email: email,
      destination: destination,
      channel: channel,
    );
  }

  Future<OtpVerificationResult> verifyRegistrationOtp({
    required String registrationId,
    String? email,
    String? destination,
    OtpChannel channel = OtpChannel.email,
    required String code,
  }) {
    return _apiClient.verifyRegistrationOtp(
      registrationId: registrationId,
      email: email,
      destination: destination,
      channel: channel,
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
    OtpChannel channel = OtpChannel.email,
  }) {
    return _apiClient.requestPasswordResetOtp(
      destination: destination,
      channel: channel,
      languagePreference: languagePreference,
    );
  }

  Future<LoginResult> resendPasswordResetCode({
    required String resetId,
    required String email,
    OtpChannel channel = OtpChannel.email,
  }) {
    return _apiClient.resendPasswordResetOtp(
      resetId: resetId,
      destination: email,
      channel: channel,
    );
  }

  Future<OtpVerificationResult> verifyResetCode({
    required String resetId,
    required String destination,
    required String code,
    OtpChannel channel = OtpChannel.email,
  }) {
    return _apiClient.verifyPasswordResetOtp(
      resetId: resetId,
      destination: destination,
      channel: channel,
      code: code,
    );
  }

  Future<OtpVerificationResult> resetPassword({
    required String resetId,
    required String destination,
    required String resetToken,
    required String newPassword,
    OtpChannel channel = OtpChannel.email,
  }) {
    return _apiClient.confirmPasswordReset(
      resetId: resetId,
      destination: destination,
      channel: channel,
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
