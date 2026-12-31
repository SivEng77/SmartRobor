import 'package:get/get.dart';
import '../../../core/services/auth_session_service.dart';
import '../../auth/repositories/login_repository.dart';
import '../view_models/home_view_model.dart';

class HomeBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    Get.lazyPut<HomeViewModel>(
      () => HomeViewModel(
        sessionService: Get.find<AuthSessionService>(),
        repository: Get.find<LoginRepository>(),
      ),
    );
  }
}
