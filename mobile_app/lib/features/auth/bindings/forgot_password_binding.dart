import 'package:get/get.dart';
import '../repositories/login_repository.dart';

class ForgotPasswordBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    // ForgotPasswordView owns a unique tagged ForgotPasswordViewModel scoped to its State.
  }
}
