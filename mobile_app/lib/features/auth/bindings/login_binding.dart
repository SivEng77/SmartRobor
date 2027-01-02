import 'package:get/get.dart';
import '../repositories/login_repository.dart';

class LoginBinding extends Bindings {
  @override
  void dependencies() {
    if (!Get.isRegistered<LoginRepository>()) {
      Get.lazyPut<LoginRepository>(() => LoginRepository());
    }
    // LoginView owns a unique tagged LoginViewModel so GetX route disposal on an
    // older /login route cannot close the live controller of a newer /login route.
  }
}
