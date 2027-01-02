import 'package:flutter/widgets.dart';
import 'package:get/get.dart';
import '../../features/auth/bindings/forgot_password_binding.dart';
import '../../features/auth/bindings/login_binding.dart';
import '../../features/auth/bindings/register_binding.dart';
import '../../features/auth/bindings/reset_password_binding.dart';
import '../../features/auth/bindings/verification_binding.dart';
import '../../features/auth/views/forgot_password_view.dart';
import '../../features/auth/views/login_view.dart';
import '../../features/auth/views/password_changed_view.dart';
import '../../features/auth/views/register_view.dart';
import '../../features/auth/views/reset_password_view.dart';
import '../../features/auth/views/verification_view.dart';
import '../../features/home/bindings/home_binding.dart';
import '../../features/home/views/home_view.dart';
import '../../features/onboarding/bindings/onboarding_binding.dart';
import '../../features/onboarding/bindings/onboarding_tour_binding.dart';
import '../../features/onboarding/views/onboarding_tour_view.dart';
import '../../features/onboarding/views/onboarding_view.dart';
import '../../features/splash/bindings/splash_binding.dart';
import '../../features/splash/views/splash_view.dart';
import 'app_routes.dart';
import 'smooth_page_transition.dart';

/// Central GetX page registry linking routes, views, and bindings.
abstract final class AppPages {
  static final List<GetPage<dynamic>> pages = [
    GetPage<void>(
      name: AppRoutes.splash,
      page: () => const SplashView(),
      binding: SplashBinding(),
      customTransition: SmoothPageTransition(SmoothTransitionStyle.fadeLift),
      curve: Curves.easeOutCubic,
      transitionDuration: const Duration(milliseconds: 420),
    ),
    GetPage<void>(
      name: AppRoutes.onboarding,
      page: () => const OnboardingView(),
      binding: OnboardingBinding(),
      // Blends the shared GradientBackground smoothly from Splash into Onboarding.
      customTransition: SmoothPageTransition(SmoothTransitionStyle.fadeLift),
      curve: Curves.easeOutCubic,
      transitionDuration: const Duration(milliseconds: 460),
    ),
    GetPage<void>(
      name: AppRoutes.onboardingTour,
      page: () => const OnboardingTourView(),
      binding: OnboardingTourBinding(),
      customTransition: SmoothPageTransition(
        SmoothTransitionStyle.horizontalFade,
      ),
      curve: Curves.easeOutCubic,
      transitionDuration: const Duration(milliseconds: 420),
    ),
    GetPage<void>(
      name: AppRoutes.login,
      page: () => const LoginView(),
      binding: LoginBinding(),
      customTransition: SmoothPageTransition(
        SmoothTransitionStyle.horizontalFade,
      ),
      curve: Curves.easeOutCubic,
      transitionDuration: const Duration(milliseconds: 440),
    ),
    GetPage<void>(
      name: AppRoutes.register,
      page: () => const RegisterView(),
      binding: RegisterBinding(),
      transition: Transition.rightToLeftWithFade,
      transitionDuration: const Duration(milliseconds: 320),
    ),
    GetPage<void>(
      name: AppRoutes.forgotPassword,
      page: () => const ForgotPasswordView(),
      binding: ForgotPasswordBinding(),
      transition: Transition.rightToLeftWithFade,
      transitionDuration: const Duration(milliseconds: 320),
    ),
    GetPage<void>(
      name: AppRoutes.verification,
      page: () => const VerificationView(),
      binding: VerificationBinding(),
      transition: Transition.rightToLeftWithFade,
      transitionDuration: const Duration(milliseconds: 320),
    ),
    GetPage<void>(
      name: AppRoutes.resetPassword,
      page: () => const ResetPasswordView(),
      binding: ResetPasswordBinding(),
      transition: Transition.rightToLeftWithFade,
      transitionDuration: const Duration(milliseconds: 320),
    ),
    GetPage<void>(
      name: AppRoutes.passwordChanged,
      page: () => const PasswordChangedView(),
      transition: Transition.fadeIn,
      transitionDuration: const Duration(milliseconds: 320),
    ),
    GetPage<void>(
      name: AppRoutes.home,
      page: () => const HomeView(),
      binding: HomeBinding(),
      transition: Transition.fadeIn,
      transitionDuration: const Duration(milliseconds: 320),
    ),
  ];
}
