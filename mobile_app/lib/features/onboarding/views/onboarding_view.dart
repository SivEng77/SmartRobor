import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/onboarding_view_model.dart';
import '../widgets/language_option_card.dart';

/// Onboarding View observing [OnboardingViewModel] via GetX.
class OnboardingView extends GetView<OnboardingViewModel> {
  const OnboardingView({super.key});

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    final horizontalPadding = MediaQuery.sizeOf(context).width < 360
        ? 20.0
        : 24.0;
    return Scaffold(
      body: GradientBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Padding(
                padding: EdgeInsets.fromLTRB(
                  horizontalPadding,
                  16,
                  horizontalPadding,
                  20,
                ),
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
                              // Reserves vertical room for larger typography and language cards on compact screens.
                              final imageHeight = (constraints.maxHeight * 0.36)
                                  .clamp(150.0, 320.0);
                              return SingleChildScrollView(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    const SizedBox(height: 16),
                                    FadeSlideEntrance(
                                      delay: Duration.zero,
                                      duration: const Duration(
                                        milliseconds: 360,
                                      ),
                                      child: Obx(() {
                                        // Subscribe to selectedLanguageCode so localized copy rebuilds immediately.
                                        final languageCode = controller
                                            .selectedLanguageCode
                                            .value;
                                        final isKhmer = languageCode == 'km';
                                        return AnimatedSwitcher(
                                          duration: disableAnimations
                                              ? Duration.zero
                                              : const Duration(
                                                  milliseconds: 200,
                                                ),
                                          layoutBuilder: _topLeftLayoutBuilder,
                                          child: Column(
                                            key: ValueKey(
                                              '${step.id}_$languageCode',
                                            ),
                                            crossAxisAlignment:
                                                CrossAxisAlignment.start,
                                            children: [
                                              Text(
                                                step.titleKey.tr,
                                                style: TextStyle(
                                                  fontSize: 25,
                                                  fontWeight: FontWeight.w800,
                                                  color: AppColors.primaryBlue,
                                                  // Extra line height prevents Khmer stacked vowels/subscripts from clipping.
                                                  height: isKhmer ? 1.4 : 1.25,
                                                ),
                                              ),
                                              const SizedBox(height: 10),
                                              Text(
                                                step.descriptionKey.tr,
                                                style: TextStyle(
                                                  fontSize: 15.5,
                                                  color: AppColors.textPrimary,
                                                  height: isKhmer ? 1.6 : 1.5,
                                                ),
                                              ),
                                            ],
                                          ),
                                        );
                                      }),
                                    ),
                                    const SizedBox(height: 16),
                                    FadeSlideEntrance(
                                      delay: const Duration(milliseconds: 70),
                                      duration: const Duration(
                                        milliseconds: 380,
                                      ),
                                      child: SizedBox(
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
                                    ),
                                    if (step.showLanguageSelector) ...[
                                      const SizedBox(height: 20),
                                      FadeSlideEntrance(
                                        delay: const Duration(
                                          milliseconds: 140,
                                        ),
                                        duration: const Duration(
                                          milliseconds: 380,
                                        ),
                                        child: Obx(
                                          () => Column(
                                            children: [
                                              for (
                                                var i = 0;
                                                i < controller.languages.length;
                                                i++
                                              ) ...[
                                                LanguageOptionCard(
                                                  language:
                                                      controller.languages[i],
                                                  isSelected:
                                                      controller
                                                          .selectedLanguageCode
                                                          .value ==
                                                      controller
                                                          .languages[i]
                                                          .code,
                                                  onTap: () =>
                                                      controller.selectLanguage(
                                                        controller.languages[i],
                                                      ),
                                                ),
                                                if (i <
                                                    controller
                                                            .languages
                                                            .length -
                                                        1)
                                                  const SizedBox(height: 14),
                                              ],
                                            ],
                                          ),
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
                      child: Obx(() {
                        final languageCode =
                            controller.selectedLanguageCode.value;
                        return FilledButton(
                          onPressed: controller.nextStep,
                          child: AnimatedSwitcher(
                            duration: disableAnimations
                                ? Duration.zero
                                : const Duration(milliseconds: 180),
                            child: Text(
                              'next'.tr,
                              key: ValueKey('next_$languageCode'),
                            ),
                          ),
                        );
                      }),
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

// Keeps left-aligned localized copy anchored top-left during cross-fade transitions.
Widget _topLeftLayoutBuilder(
  Widget? currentChild,
  List<Widget> previousChildren,
) {
  return Stack(
    alignment: Alignment.topLeft,
    children: [...previousChildren, ?currentChild],
  );
}
