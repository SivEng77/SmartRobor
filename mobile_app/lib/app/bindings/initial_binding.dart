import 'package:get/get.dart';
import '../../core/services/app_preferences_service.dart';
import '../../core/services/auth_session_service.dart';

/// Registers global singletons available for the lifetime of the application.
class InitialBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<AppPreferencesService>()) {
      Get.put<AppPreferencesService>(AppPreferencesService(), permanent: true);
    }
    if (!Get.isRegistered<AuthSessionService>()) {
      Get.put<AuthSessionService>(AuthSessionService(), permanent: true);
    }
  }
}
