import '../../../core/validation/phone_validator.dart';
import 'forgot_password_models.dart';

/// Payload for 2-step email or PlasGate SMS OTP signup.
class RegisterRequestModel {
  const RegisterRequestModel({
    required this.fullName,
    required this.identifier,
    required this.password,
    required this.agreedToTerms,
    this.phone,
    this.languagePreference,
    this.verificationChannel = OtpChannel.email,
  });

  final String fullName;
  final String identifier;
  final String password;
  final bool agreedToTerms;
  final String? phone;
  final String? languagePreference;
  final OtpChannel verificationChannel;

  Map<String, dynamic> toJson() {
    final lang = (languagePreference == 'km' || languagePreference == 'en')
        ? languagePreference
        : 'km';
    if (verificationChannel == OtpChannel.sms) {
      final rawPhone = (phone != null && phone!.trim().isNotEmpty)
          ? phone!.trim()
          : identifier.trim();
      final canonicalPhone = PhoneValidator.normalize(rawPhone) ?? rawPhone;
      return {
        'phone': canonicalPhone,
        'password': password,
        'fullName': fullName.trim(),
        'languagePreference': lang,
        'verificationChannel': 'SMS',
      };
    }

    final trimmedPhone = phone?.trim();
    final canonicalPhone = (trimmedPhone != null && trimmedPhone.isNotEmpty)
        ? (PhoneValidator.normalize(trimmedPhone) ?? trimmedPhone)
        : null;
    return {
      'email': identifier.trim(),
      'password': password,
      'fullName': fullName.trim(),
      if (canonicalPhone != null && canonicalPhone.isNotEmpty)
        'phone': canonicalPhone,
      'languagePreference': lang,
      'verificationChannel': 'EMAIL',
    };
  }
}
