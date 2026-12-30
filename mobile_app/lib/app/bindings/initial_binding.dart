import 'package:get/get.dart';
import '../../core/services/app_preferences_service.dart';

/// Registers global singletons available for the lifetime of the application.
class InitialBinding extends Bindings {
  @override
  void dependencies() {
    Get.put<AppPreferencesService>(AppPreferencesService(), permanent: true);
  }
}
