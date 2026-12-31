/// Represents one slide/step in the onboarding flow.
class OnboardingStepModel {
  const OnboardingStepModel({
    required this.id,
    required this.titleKey,
    required this.descriptionKey,
    this.showLanguageSelector = false,
  });

  final String id;
  final String titleKey;
  final String descriptionKey;
  final bool showLanguageSelector;
}
