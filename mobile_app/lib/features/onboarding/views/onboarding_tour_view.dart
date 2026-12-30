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
    return Scaffold(
      body: GradientBackground(
        child: SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(24, 12, 24, 24),
            child: Column(
              children: [
                // Top bar: SmartRobor logo on the left, Skip on the right.
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Image.asset(
                      AppAssets.logo,
                      height: 30,
                      fit: BoxFit.contain,
                    ),
                    TextButton(
                      onPressed: controller.skip,
                      style: TextButton.styleFrom(
                        foregroundColor: AppColors.primaryBlue,
                        textStyle: const TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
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
                          final imageHeight =
                              (constraints.maxHeight * 0.54).clamp(200.0, 340.0);
                          return SingleChildScrollView(
                            child: Column(
                              children: [
                                const SizedBox(height: 12),
                                SizedBox(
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
                                const SizedBox(height: 20),
                                Text(
                                  page.titleKey.tr,
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(
                                    fontSize: 22,
                                    fontWeight: FontWeight.w800,
                                    color: AppColors.darkNavy,
                                    height: 1.25,
                                  ),
                                ),
                                const SizedBox(height: 12),
                                Padding(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 8,
                                  ),
                                  child: Text(
                                    page.descriptionKey.tr,
                                    textAlign: TextAlign.center,
                                    style: const TextStyle(
                                      fontSize: 13.5,
                                      color: AppColors.textSecondary,
                                      height: 1.45,
                                    ),
                                  ),
                                ),
                              ],
                            ),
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
                  () => controller.isFirstPage
                      ? _FirstPageBottomActions(
                          onNext: controller.nextPage,
                          onSkipToHomepage: controller.skip,
                        )
                      : _PagedBottomActions(
                          isLastPage: controller.isLastPage,
                          onBack: controller.previousPage,
                          onNext: controller.nextPage,
                        ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _FirstPageBottomActions extends StatelessWidget {
  const _FirstPageBottomActions({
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
          height: 50,
          child: FilledButton(
            onPressed: onNext,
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
          ),
        ),
        const SizedBox(height: 8),
        TextButton(
          onPressed: onSkipToHomepage,
          style: TextButton.styleFrom(
            foregroundColor: AppColors.primaryBlue,
            textStyle: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
            ),
          ),
          child: Text('skip_to_homepage'.tr),
        ),
      ],
    );
  }
}

class _PagedBottomActions extends StatelessWidget {
  const _PagedBottomActions({
    required this.isLastPage,
    required this.onBack,
    required this.onNext,
  });

  final bool isLastPage;
  final VoidCallback onBack;
  final VoidCallback onNext;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        TextButton(
          onPressed: onBack,
          style: TextButton.styleFrom(
            foregroundColor: AppColors.primaryBlue,
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
            textStyle: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
            ),
          ),
          child: Text('back'.tr),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: SizedBox(
            height: 50,
            child: FilledButton(
              onPressed: onNext,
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
              child: Text(isLastPage ? 'get_started'.tr : 'next'.tr),
            ),
          ),
        ),
      ],
    );
  }
}
