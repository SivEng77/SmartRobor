/// Represents a selectable UI language shown during onboarding.
class LanguageModel {
  const LanguageModel({
    required this.code,
    required this.countryCode,
    required this.title,
    required this.subtitle,
  });

  final String code;
  final String countryCode;
  final String title;
  final String subtitle;
}
