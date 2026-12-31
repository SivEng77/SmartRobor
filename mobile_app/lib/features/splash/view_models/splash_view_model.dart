import 'dart:async';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/services/app_preferences_service.dart';

/// ViewModel for the Splash screen. Routes to Onboarding after [splashDuration].
class SplashViewModel extends GetxController {
  SplashViewModel({
    required AppPreferencesService preferencesService,
    this.splashDuration = const Duration(milliseconds: 1800),
  }) : _preferencesService = preferencesService;

  // Retained for future routing decisions once post-onboarding screens are added.
  // ignore: unused_field
  final AppPreferencesService _preferencesService;
  final Duration splashDuration;
  Timer? _navigationTimer;

  @override
  void onReady() {
    super.onReady();
    _navigationTimer = Timer(splashDuration, _navigateNext);
  }

  void _navigateNext() {
    Get.offNamed(AppRoutes.onboarding);
  }

  @override
  void onClose() {
    _navigationTimer?.cancel();
    super.onClose();
  }
}
