import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../repositories/login_repository.dart';
import '../view_models/forgot_password_view_model.dart';

class ForgotPasswordBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    Get.lazyPut<ForgotPasswordViewModel>(
      () => ForgotPasswordViewModel(
        repository: Get.find<LoginRepository>(),
        preferencesService: Get.find<AppPreferencesService>(),
      ),
    );
  }
}
