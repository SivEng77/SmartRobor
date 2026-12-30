import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../view_models/splash_view_model.dart';

class SplashBinding extends Bindings {
  @override
  void dependencies() {
    Get.lazyPut<SplashViewModel>(
      () => SplashViewModel(
        preferencesService: Get.find<AppPreferencesService>(),
      ),
    );
  }
}
