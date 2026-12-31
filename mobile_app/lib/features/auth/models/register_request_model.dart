/// Payload for 2-step email OTP signup.
class RegisterRequestModel {
  const RegisterRequestModel({
    required this.fullName,
    required this.identifier,
    required this.password,
    required this.agreedToTerms,
    this.phone,
    this.languagePreference,
  });

  final String fullName;
  final String identifier;
  final String password;
  final bool agreedToTerms;
  final String? phone;
  final String? languagePreference;

  Map<String, dynamic> toJson() {
    final normalizedPhone = phone?.trim();
    final lang = (languagePreference == 'km' || languagePreference == 'en')
        ? languagePreference
        : 'km';
    return {
      'email': identifier.trim(),
      'password': password,
      'fullName': fullName.trim(),
      if (normalizedPhone != null && normalizedPhone.isNotEmpty)
        'phone': normalizedPhone,
      'languagePreference': lang,
    };
  }
}
