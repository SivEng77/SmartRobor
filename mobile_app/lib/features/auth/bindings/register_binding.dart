import 'package:get/get.dart';
import '../repositories/login_repository.dart';

class RegisterBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    // RegisterView owns a unique tagged RegisterViewModel scoped to its State.
  }
}
