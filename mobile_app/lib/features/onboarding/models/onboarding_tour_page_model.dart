/// Represents one slide in the 4-screen onboarding walkthrough.
class OnboardingTourPageModel {
  const OnboardingTourPageModel({
    required this.id,
    required this.titleKey,
    required this.descriptionKey,
    required this.imageAsset,
  });

  final String id;
  final String titleKey;
  final String descriptionKey;
  final String imageAsset;
}
