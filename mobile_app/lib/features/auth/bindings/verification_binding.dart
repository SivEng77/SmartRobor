import 'package:get/get.dart';
import '../../../core/services/app_preferences_service.dart';
import '../../../core/services/auth_session_service.dart';
import '../repositories/login_repository.dart';
import '../view_models/verification_view_model.dart';

class VerificationBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    Get.lazyPut<VerificationViewModel>(
      () => VerificationViewModel(
        repository: Get.find<LoginRepository>(),
        sessionService: Get.find<AuthSessionService>(),
        preferencesService: Get.find<AppPreferencesService>(),
      ),
    );
  }
}
