import 'login_request_model.dart';

/// OTP delivery channel matching backend `OtpChannel`.
enum OtpChannel { email, sms }

/// OTP flow type (forgot password vs registration).
enum VerificationPurpose { passwordReset, registration }

/// Route args for Verification and Reset Password.
class VerificationRouteArgs {
  const VerificationRouteArgs({
    required this.destination,
    this.showSentBanner = true,
    this.purpose = VerificationPurpose.passwordReset,
    this.channel = OtpChannel.email,
    this.phone,
    this.registrationId,
    this.resetId,
    this.resetToken,
    this.expiresInSeconds = 180,
    this.resendCooldownSeconds = 30,
  });

  final String destination;
  final bool showSentBanner;
  final VerificationPurpose purpose;
  final OtpChannel channel;
  final String? phone;
  final String? registrationId;
  final String? resetId;
  final String? resetToken;
  final int expiresInSeconds;
  final int resendCooldownSeconds;
}

/// Result of OTP verify or password reset.
class OtpVerificationResult {
  const OtpVerificationResult({
    required this.success,
    required this.messageKey,
    this.session,
    this.resetId,
    this.resetToken,
    this.statusCode,
    this.serverMessage,
    this.expiresInSeconds,
    this.resendCooldownSeconds,
  });

  final bool success;
  final String messageKey;
  final AuthSessionModel? session;
  final String? resetId;
  final String? resetToken;
  final int? statusCode;
  final String? serverMessage;
  final int? expiresInSeconds;
  final int? resendCooldownSeconds;
}
