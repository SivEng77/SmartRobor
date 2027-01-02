import 'package:get/get.dart';
import '../repositories/home_repository.dart';
import '../view_models/home_view_model.dart';

class HomeBinding extends Bindings {
  @override
  void dependencies() {
    Get.lazyPut<HomeRepository>(() => HomeRepository());
    Get.lazyPut<HomeViewModel>(
      () => HomeViewModel(repository: Get.find<HomeRepository>()),
    );
  }
}
