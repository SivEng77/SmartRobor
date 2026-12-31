import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/services/auth_session_service.dart';
import '../repositories/login_repository.dart';
import '../view_models/login_view_model.dart';

class LoginBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    Get.lazyPut<LoginViewModel>(
      () => LoginViewModel(
        repository: Get.find<LoginRepository>(),
        preferencesService: Get.find<AppPreferencesService>(),
        sessionService: Get.find<AuthSessionService>(),
      ),
    );
  }
}
