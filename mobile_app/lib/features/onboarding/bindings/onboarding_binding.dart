import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../repositories/onboarding_repository.dart';
import '../view_models/onboarding_view_model.dart';

class OnboardingBinding extends Bindings {
  @override
  void dependencies() {
    Get.lazyPut<OnboardingRepository>(() => OnboardingRepository());
    Get.lazyPut<OnboardingViewModel>(
      () => OnboardingViewModel(
        repository: Get.find<OnboardingRepository>(),
        preferencesService: Get.find<AppPreferencesService>(),
      ),
    );
  }
}
