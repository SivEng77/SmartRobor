import 'package:get/get.dart';
import '../repositories/login_repository.dart';
import '../view_models/reset_password_view_model.dart';

class ResetPasswordBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    Get.lazyPut<ResetPasswordViewModel>(
      () => ResetPasswordViewModel(repository: Get.find<LoginRepository>()),
    );
  }
}
