import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/onboarding_view_model.dart';
import '../widgets/language_option_card.dart';

/// Onboarding View observing [OnboardingViewModel] via GetX.
class OnboardingView extends GetView<OnboardingViewModel> {
  const OnboardingView({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: GradientBackground(
        child: SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(24, 16, 24, 24),
            child: Column(
              children: [
                Expanded(
                  child: PageView.builder(
                    controller: controller.pageController,
                    itemCount: controller.steps.length,
                    onPageChanged: controller.onPageChanged,
                    itemBuilder: (context, index) {
                      final step = controller.steps[index];
                      return LayoutBuilder(
                        builder: (context, constraints) {
                          final imageHeight =
                              (constraints.maxHeight * 0.44).clamp(210.0, 340.0);
                          return SingleChildScrollView(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const SizedBox(height: 16),
                                Obx(() {
                                  // Subscribe to selectedLanguageCode so localized copy rebuilds immediately.
                                  controller.selectedLanguageCode.value;
                                  return Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        step.titleKey.tr,
                                        style: const TextStyle(
                                          fontSize: 22,
                                          fontWeight: FontWeight.w700,
                                          color: AppColors.primaryBlue,
                                          height: 1.25,
                                        ),
                                      ),
                                      const SizedBox(height: 10),
                                      Text(
                                        step.descriptionKey.tr,
                                        style: const TextStyle(
                                          fontSize: 13.5,
                                          color: AppColors.textPrimary,
                                          height: 1.45,
                                        ),
                                      ),
                                    ],
                                  );
                                }),
                                const SizedBox(height: 16),
                                SizedBox(
                                  height: imageHeight,
                                  child: Center(
                                    child: Image.asset(
                                      AppAssets.onboarding1,
                                      width: double.infinity,
                                      height: imageHeight,
                                      fit: BoxFit.contain,
                                    ),
                                  ),
                                ),
                                if (step.showLanguageSelector) ...[
                                  const SizedBox(height: 20),
                                  Obx(
                                    () => Column(
                                      children: [
                                        for (var i = 0;
                                            i < controller.languages.length;
                                            i++) ...[
                                          LanguageOptionCard(
                                            language: controller.languages[i],
                                            isSelected: controller
                                                    .selectedLanguageCode
                                                    .value ==
                                                controller.languages[i].code,
                                            onTap: () =>
                                                controller.selectLanguage(
                                              controller.languages[i],
                                            ),
                                          ),
                                          if (i <
                                              controller.languages.length - 1)
                                            const SizedBox(height: 12),
                                        ],
                                      ],
                                    ),
                                  ),
                                ],
                              ],
                            ),
                          );
                        },
                      );
                    },
                  ),
                ),
                const SizedBox(height: 16),
                SizedBox(
                  width: double.infinity,
                  height: 50,
                  child: Obx(() {
                    controller.selectedLanguageCode.value;
                    return FilledButton(
                      onPressed: controller.nextStep,
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.primaryBlue,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                        textStyle: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      child: Text('next'.tr),
                    );
                  }),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
