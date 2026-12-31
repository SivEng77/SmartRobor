import '../../../core/constants/app_assets.dart';
import '../models/language_model.dart';
import '../models/onboarding_step_model.dart';
import '../models/onboarding_tour_page_model.dart';

/// Data source for onboarding steps, tour slides, and supported languages.
class OnboardingRepository {
  List<LanguageModel> getSupportedLanguages() => const [
        LanguageModel(
          code: 'en',
          countryCode: 'US',
          title: 'English',
          subtitle: 'Continue in English',
        ),
        LanguageModel(
          code: 'km',
          countryCode: 'KH',
          title: 'ភាសាខ្មែរ',
          subtitle: 'Khmer',
        ),
      ];

  List<OnboardingStepModel> getOnboardingSteps() => const [
        OnboardingStepModel(
          id: 'connect_grow',
          titleKey: 'onboarding_1_title',
          descriptionKey: 'onboarding_1_desc',
          showLanguageSelector: true,
        ),
      ];

  List<OnboardingTourPageModel> getTourPages() => const [
        OnboardingTourPageModel(
          id: 'plan_ai',
          titleKey: 'tour_1_title',
          descriptionKey: 'tour_1_desc',
          imageAsset: AppAssets.onboarding2,
        ),
        OnboardingTourPageModel(
          id: 'launch_roadmap',
          titleKey: 'tour_2_title',
          descriptionKey: 'tour_2_desc',
          imageAsset: AppAssets.onboarding3,
        ),
        OnboardingTourPageModel(
          id: 'open_shop',
          titleKey: 'tour_3_title',
          descriptionKey: 'tour_3_desc',
          imageAsset: AppAssets.onboarding4,
        ),
        OnboardingTourPageModel(
          id: 'track_sales',
          titleKey: 'tour_4_title',
          descriptionKey: 'tour_4_desc',
          imageAsset: AppAssets.onboarding5,
        ),
      ];
}
