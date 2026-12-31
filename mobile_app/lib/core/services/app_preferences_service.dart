import 'dart:ui';
import 'package:get/get.dart';

/// Stores lightweight app-level preferences (locale and onboarding status).
/// Swap backing fields with SharedPreferences / GetStorage when persistence
/// across app restarts is needed.
class AppPreferencesService extends GetxService {
  final RxString languageCode = 'en'.obs;
  final RxString countryCode = 'US'.obs;
  final RxBool onboardingCompleted = false.obs;
  final RxBool rememberMe = true.obs;
  final RxString rememberedIdentifier = ''.obs;

  Locale get currentLocale => Locale(languageCode.value, countryCode.value);

  void setLanguage({
    required String code,
    required String country,
  }) {
    final nextLocale = Locale(code, country);
    languageCode.value = code;
    countryCode.value = country;
    Get.locale = nextLocale;
    Get.rootController.update();
  }

  void markOnboardingCompleted() {
    onboardingCompleted.value = true;
  }

  void saveRememberedLogin({
    required bool remember,
    required String identifier,
  }) {
    rememberMe.value = remember;
    rememberedIdentifier.value = remember ? identifier : '';
  }
}
