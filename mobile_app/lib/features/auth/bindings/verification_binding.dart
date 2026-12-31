import 'package:get/get.dart';
import '../repositories/login_repository.dart';
import '../view_models/verification_view_model.dart';

class VerificationBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    Get.lazyPut<VerificationViewModel>(
      () => VerificationViewModel(repository: Get.find<LoginRepository>()),
    );
  }
}
