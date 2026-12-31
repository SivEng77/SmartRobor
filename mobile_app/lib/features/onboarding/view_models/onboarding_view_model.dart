import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../models/language_model.dart';
import '../models/onboarding_step_model.dart';
import '../repositories/onboarding_repository.dart';

/// ViewModel for the Onboarding flow (GetX Controller).
class OnboardingViewModel extends GetxController {
  OnboardingViewModel({
    required this._repository,
    required this._preferencesService,
  });

  final OnboardingRepository _repository;
  final AppPreferencesService _preferencesService;

  final PageController pageController = PageController();
  final RxInt currentPage = 0.obs;
  late final RxString selectedLanguageCode;

  late final List<LanguageModel> languages;
  late final List<OnboardingStepModel> steps;

  @override
  void onInit() {
    super.onInit();
    languages = _repository.getSupportedLanguages();
    steps = _repository.getOnboardingSteps();
    selectedLanguageCode = _preferencesService.languageCode.value.obs;
  }

  bool get isLastPage => currentPage.value >= steps.length - 1;

  OnboardingStepModel get currentStep => steps[currentPage.value];

  void onPageChanged(int index) {
    currentPage.value = index;
  }

  void selectLanguage(LanguageModel language) {
    selectedLanguageCode.value = language.code;
    _preferencesService.setLanguage(
      code: language.code,
      country: language.countryCode,
    );
  }

  void nextStep() {
    if (isLastPage) {
      completeOnboarding();
      return;
    }
    pageController.nextPage(
      duration: const Duration(milliseconds: 300),
      curve: Curves.easeInOut,
    );
  }

  void completeOnboarding() {
    Get.toNamed(AppRoutes.onboardingTour);
  }

  @override
  void onClose() {
    pageController.dispose();
    super.onClose();
  }
}
