/// Arguments passed from Forgot Password to the Verification screen.
class VerificationRouteArgs {
  const VerificationRouteArgs({
    required this.destination,
    this.showSentBanner = true,
  });

  final String destination;
  final bool showSentBanner;
}

/// Result returned when verifying a 6-digit password reset OTP code.
class OtpVerificationResult {
  const OtpVerificationResult({
    required this.success,
    required this.messageKey,
  });

  final bool success;
  final String messageKey;
}
