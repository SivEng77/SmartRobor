import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../app/routes/app_routes.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../widgets/auth_security_illustrations.dart';
import '../widgets/login_gradient_button.dart';

/// Terminal success screen displayed after resetting the password.
class PasswordChangedView extends StatelessWidget {
  const PasswordChangedView({super.key});

  @override
  Widget build(BuildContext context) {
    final screenSize = MediaQuery.sizeOf(context);
    final horizontalPadding = screenSize.width < 360 ? 20.0 : 24.0;
    final illustrationHeight = (screenSize.height * 0.30).clamp(160.0, 260.0);
    final isKhmer = Get.locale?.languageCode == 'km';

    return Scaffold(
      body: GradientBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: SingleChildScrollView(
                padding: EdgeInsets.fromLTRB(
                  horizontalPadding,
                  52,
                  horizontalPadding,
                  24,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    FadeSlideEntrance(
                      delay: Duration.zero,
                      duration: const Duration(milliseconds: 340),
                      child: Padding(
                        padding: const EdgeInsets.only(left: 16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'password_changed_title'.tr,
                              style: TextStyle(
                                fontSize: 26,
                                fontWeight: FontWeight.w800,
                                color: AppColors.primaryBlue,
                                height: isKhmer ? 1.42 : 1.25,
                              ),
                            ),
                            const SizedBox(height: 10),
                            Text(
                              'password_changed_subtitle'.tr,
                              style: TextStyle(
                                fontSize: 15.5,
                                fontWeight: FontWeight.w400,
                                color: AppColors.textPrimary,
                                height: isKhmer ? 1.6 : 1.5,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 44),
                    FadeSlideEntrance(
                      delay: const Duration(milliseconds: 70),
                      duration: const Duration(milliseconds: 380),
                      child: Center(
                        child: PasswordChangedIllustration(
                          height: illustrationHeight,
                        ),
                      ),
                    ),
                    const SizedBox(height: 60),
                    FadeSlideEntrance(
                      delay: const Duration(milliseconds: 120),
                      duration: const Duration(milliseconds: 360),
                      child: Text(
                        'password_changed_description'.tr,
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          fontSize: 15.5,
                          fontWeight: FontWeight.w500,
                          color: AppColors.primaryBlue,
                          height: isKhmer ? 1.55 : 1.4,
                        ),
                      ),
                    ),
                    const SizedBox(height: 22),
                    FadeSlideEntrance(
                      delay: const Duration(milliseconds: 160),
                      duration: const Duration(milliseconds: 360),
                      child: LoginGradientButton(
                        label: 'reset_back_to_sign_in'.tr,
                        onPressed: () => Get.offAllNamed<void>(AppRoutes.login),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
