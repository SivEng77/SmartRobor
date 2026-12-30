import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../repositories/onboarding_repository.dart';
import '../view_models/onboarding_tour_view_model.dart';

class OnboardingTourBinding extends Bindings {
  @override
  void dependencies() {
    Get.lazyPut<OnboardingRepository>(() => OnboardingRepository());
    Get.lazyPut<OnboardingTourViewModel>(
      () => OnboardingTourViewModel(
        repository: Get.find<OnboardingRepository>(),
        preferencesService: Get.find<AppPreferencesService>(),
      ),
    );
  }
}
