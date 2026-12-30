import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/onboarding_tour_view_model.dart';
import '../widgets/onboarding_dot_indicator.dart';

/// 4-screen feature walkthrough shown after language selection.
class OnboardingTourView extends GetView<OnboardingTourViewModel> {
  const OnboardingTourView({super.key});

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    final isKhmer = Get.locale?.languageCode == 'km';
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
                  12,
                  horizontalPadding,
                  20,
                ),
                child: Column(
                  children: [
                    // Top bar: SmartRobor logo on the left, Skip on the right.
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        // logo.png is 1:1 with a stacked wordmark, so 48 dp keeps text legible and matches the Skip tap target.
                        Image.asset(
                          AppAssets.logo,
                          height: 48,
                          fit: BoxFit.contain,
                        ),
                        TextButton(
                          onPressed: controller.skip,
                          child: Text('skip'.tr),
                        ),
                      ],
                    ),
                    // 4-page swipeable walkthrough content.
                    Expanded(
                      child: PageView.builder(
                        controller: controller.pageController,
                        itemCount: controller.pages.length,
                        onPageChanged: controller.onPageChanged,
                        itemBuilder: (context, index) {
                          final page = controller.pages[index];
                          return LayoutBuilder(
                            builder: (context, constraints) {
                              final imageHeight = (constraints.maxHeight * 0.50)
                                  .clamp(200.0, 360.0);
                              return AnimatedBuilder(
                                animation: controller.pageController,
                                builder: (context, _) {
                                  double delta = 0.0;
                                  // Guard against first-frame PageController access before layout dimensions exist.
                                  if (!disableAnimations &&
                                      controller.pageController.hasClients &&
                                      controller
                                          .pageController
                                          .position
                                          .hasContentDimensions) {
                                    final current =
                                        controller.pageController.page ??
                                        controller.currentPage.value.toDouble();
                                    delta = (current - index).clamp(-1.0, 1.0);
                                  }
                                  final absDelta = delta.abs();
                                  final imageScale = 1.0 - (absDelta * 0.08);
                                  final opacity = (1.0 - (absDelta * 0.55))
                                      .clamp(0.45, 1.0);
                                  final textOffsetX = -delta * 24.0;
                                  return SingleChildScrollView(
                                    child: Column(
                                      children: [
                                        const SizedBox(height: 12),
                                        Transform.scale(
                                          scale: imageScale,
                                          child: Opacity(
                                            opacity: opacity,
                                            child: SizedBox(
                                              height: imageHeight,
                                              child: Center(
                                                child: Image.asset(
                                                  page.imageAsset,
                                                  width: double.infinity,
                                                  height: imageHeight,
                                                  fit: BoxFit.contain,
                                                ),
                                              ),
                                            ),
                                          ),
                                        ),
                                        const SizedBox(height: 24),
                                        Transform.translate(
                                          offset: Offset(textOffsetX, 0),
                                          child: Opacity(
                                            opacity: opacity,
                                            child: Column(
                                              children: [
                                                Text(
                                                  page.titleKey.tr,
                                                  textAlign: TextAlign.center,
                                                  style: TextStyle(
                                                    fontSize: 26,
                                                    fontWeight: FontWeight.w800,
                                                    color: AppColors.darkNavy,
                                                    // Extra line height prevents Khmer stacked vowels/subscripts from clipping.
                                                    height: isKhmer
                                                        ? 1.42
                                                        : 1.25,
                                                  ),
                                                ),
                                                const SizedBox(height: 12),
                                                Padding(
                                                  padding:
                                                      const EdgeInsets.symmetric(
                                                        horizontal: 8,
                                                      ),
                                                  child: Text(
                                                    page.descriptionKey.tr,
                                                    textAlign: TextAlign.center,
                                                    style: TextStyle(
                                                      fontSize: 15.5,
                                                      color: AppColors
                                                          .textSecondary,
                                                      height: isKhmer
                                                          ? 1.65
                                                          : 1.5,
                                                    ),
                                                  ),
                                                ),
                                              ],
                                            ),
                                          ),
                                        ),
                                      ],
                                    ),
                                  );
                                },
                              );
                            },
                          );
                        },
                      ),
                    ),
                    const SizedBox(height: 16),
                    Obx(
                      () => OnboardingDotIndicator(
                        count: controller.pages.length,
                        currentIndex: controller.currentPage.value,
                      ),
                    ),
                    const SizedBox(height: 20),
                    Obx(
                      () => AnimatedSwitcher(
                        duration: disableAnimations
                            ? Duration.zero
                            : const Duration(milliseconds: 220),
                        switchInCurve: Curves.easeOutCubic,
                        switchOutCurve: Curves.easeInCubic,
                        child: controller.isFirstPage
                            ? _FirstPageBottomActions(
                                key: const ValueKey('first_actions'),
                                onNext: controller.nextPage,
                                onSkipToHomepage: controller.skip,
                              )
                            : _PagedBottomActions(
                                key: const ValueKey('paged_actions'),
                                isLastPage: controller.isLastPage,
                                onBack: controller.previousPage,
                                onNext: controller.nextPage,
                              ),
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

class _FirstPageBottomActions extends StatelessWidget {
  const _FirstPageBottomActions({
    super.key,
    required this.onNext,
    required this.onSkipToHomepage,
  });

  final VoidCallback onNext;
  final VoidCallback onSkipToHomepage;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: double.infinity,
          child: FilledButton(onPressed: onNext, child: Text('next'.tr)),
        ),
        const SizedBox(height: 6),
        SizedBox(
          width: double.infinity,
          child: TextButton(
            onPressed: onSkipToHomepage,
            child: Text('skip_to_homepage'.tr),
          ),
        ),
      ],
    );
  }
}

class _PagedBottomActions extends StatelessWidget {
  const _PagedBottomActions({
    super.key,
    required this.isLastPage,
    required this.onBack,
    required this.onNext,
  });

  final bool isLastPage;
  final VoidCallback onBack;
  final VoidCallback onNext;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    return Row(
      children: [
        TextButton(
          onPressed: onBack,
          style: TextButton.styleFrom(
            // Matches 54 dp primary CTA height for balanced row alignment.
            minimumSize: const Size(72, 54),
            padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
            textStyle: const TextStyle(
              fontSize: 15.5,
              fontWeight: FontWeight.w600,
            ),
          ),
          child: Text('back'.tr),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: FilledButton(
            onPressed: onNext,
            child: AnimatedSwitcher(
              duration: disableAnimations
                  ? Duration.zero
                  : const Duration(milliseconds: 180),
              child: Text(
                isLastPage ? 'get_started'.tr : 'next'.tr,
                key: ValueKey(isLastPage ? 'get_started' : 'next'),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
