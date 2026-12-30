import 'package:get/get.dart';
import '../../features/onboarding/bindings/onboarding_binding.dart';
import '../../features/onboarding/bindings/onboarding_tour_binding.dart';
import '../../features/onboarding/views/onboarding_tour_view.dart';
import '../../features/onboarding/views/onboarding_view.dart';
import '../../features/splash/bindings/splash_binding.dart';
import '../../features/splash/views/splash_view.dart';
import 'app_routes.dart';

/// Central GetX page registry linking routes, views, and bindings.
abstract final class AppPages {
  static final List<GetPage<dynamic>> pages = [
    GetPage<void>(
      name: AppRoutes.splash,
      page: () => const SplashView(),
      binding: SplashBinding(),
    ),
    GetPage<void>(
      name: AppRoutes.onboarding,
      page: () => const OnboardingView(),
      binding: OnboardingBinding(),
      // Blends the shared GradientBackground smoothly from Splash into Onboarding.
      transition: Transition.fadeIn,
      transitionDuration: const Duration(milliseconds: 350),
    ),
    GetPage<void>(
      name: AppRoutes.onboardingTour,
      page: () => const OnboardingTourView(),
      binding: OnboardingTourBinding(),
      transition: Transition.rightToLeftWithFade,
      transitionDuration: const Duration(milliseconds: 320),
    ),
  ];
}
