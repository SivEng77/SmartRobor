import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';
import '../models/onboarding_tour_page_model.dart';
import '../repositories/onboarding_repository.dart';

/// ViewModel for the 4-screen Onboarding Walkthrough.
/// PageController is owned by OnboardingTourView's State so exit transitions stay safe.
class OnboardingTourViewModel extends GetxController {
  OnboardingTourViewModel({
    required this._repository,
    required this._preferencesService,
  });

  final OnboardingRepository _repository;
  final AppPreferencesService _preferencesService;

  final RxInt currentPage = 0.obs;
  late final List<OnboardingTourPageModel> pages;

  @override
  void onInit() {
    super.onInit();
    pages = _repository.getTourPages();
  }

  bool get isFirstPage => currentPage.value == 0;
  bool get isLastPage => currentPage.value >= pages.length - 1;

  void onPageChanged(int index) {
    currentPage.value = index;
  }

  void skip() => completeTour();

  void completeTour() {
    _preferencesService.markOnboardingCompleted();
    Get.offAllNamed<void>(AppRoutes.login);
  }
}
