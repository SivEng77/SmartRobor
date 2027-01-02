import 'package:get/get.dart';
import '../repositories/login_repository.dart';

class ResetPasswordBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    // ResetPasswordView owns a unique tagged ResetPasswordViewModel scoped to its State.
  }
}
