import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/onboarding_tour_view_model.dart';
import '../widgets/onboarding_dot_indicator.dart';

/// 4-screen feature walkthrough shown after language selection.
/// Owns its PageController so exit transitions never use a disposed controller.
class OnboardingTourView extends StatefulWidget {
  const OnboardingTourView({super.key});

  @override
  State<OnboardingTourView> createState() => _OnboardingTourViewState();
}

class _OnboardingTourViewState extends State<OnboardingTourView> {
  late final OnboardingTourViewModel controller;
  late final PageController _pageController;

  @override
  void initState() {
    super.initState();
    controller = Get.find<OnboardingTourViewModel>();
    _pageController = PageController();
  }

  void _nextPage() {
    if (controller.isLastPage) {
      controller.completeTour();
      return;
    }
    if (_pageController.hasClients) {
      final disableAnimations = MediaQuery.disableAnimationsOf(context);
      final nextIndex = controller.currentPage.value + 1;
      if (disableAnimations) {
        if (nextIndex < controller.pages.length) {
          _pageController.jumpToPage(nextIndex);
        }
        return;
      }
      _pageController.nextPage(
        duration: const Duration(milliseconds: 380),
        curve: Curves.easeOutCubic,
      );
    }
  }

  void _previousPage() {
    if (controller.isFirstPage) {
      Get.back<void>();
      return;
    }
    if (_pageController.hasClients) {
      final disableAnimations = MediaQuery.disableAnimationsOf(context);
      final previousIndex = controller.currentPage.value - 1;
      if (disableAnimations) {
        if (previousIndex >= 0) {
          _pageController.jumpToPage(previousIndex);
        }
        return;
      }
      _pageController.previousPage(
        duration: const Duration(milliseconds: 380),
        curve: Curves.easeOutCubic,
      );
    }
  }

  void _animateToPage(int index) {
    if (!_pageController.hasClients ||
        index < 0 ||
        index >= controller.pages.length ||
        index == controller.currentPage.value) {
      return;
    }
    if (MediaQuery.disableAnimationsOf(context)) {
      _pageController.jumpToPage(index);
      return;
    }
    _pageController.animateToPage(
      index,
      duration: const Duration(milliseconds: 380),
      curve: Curves.easeOutCubic,
    );
  }

  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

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
                    // Keep beginScale at 1.0 so the logo keeps its exact 48 dp layout height.
                    FadeSlideEntrance(
                      delay: const Duration(milliseconds: 60),
                      duration: const Duration(milliseconds: 360),
                      offsetY: -10,
                      child: Row(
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
                    ),
                    // 4-page swipeable walkthrough content.
                    Expanded(
                      child: FadeSlideEntrance(
                        delay: const Duration(milliseconds: 120),
                        duration: const Duration(milliseconds: 420),
                        offsetY: 18,
                        beginScale: 0.96,
                        child: PageView.builder(
                          controller: _pageController,
                          itemCount: controller.pages.length,
                          onPageChanged: controller.onPageChanged,
                          itemBuilder: (context, index) {
                            final page = controller.pages[index];
                            return LayoutBuilder(
                              builder: (context, constraints) {
                                final imageHeight =
                                    (constraints.maxHeight * 0.50).clamp(
                                      200.0,
                                      360.0,
                                    );
                                return AnimatedBuilder(
                                  animation: _pageController,
                                  builder: (context, _) {
                                    double delta = 0.0;
                                    // Guard against first-frame PageController access before layout dimensions exist.
                                    if (!disableAnimations &&
                                        _pageController.hasClients &&
                                        _pageController
                                            .position
                                            .hasContentDimensions) {
                                      final current =
                                          _pageController.page ??
                                          controller.currentPage.value
                                              .toDouble();
                                      delta = (current - index).clamp(
                                        -1.0,
                                        1.0,
                                      );
                                    }
                                    final absDelta = delta.abs();
                                    // Layered scroll-driven parallax stays finite and pumpAndSettle-safe.
                                    final imageScale = 1.0 - (absDelta * 0.10);
                                    final imageOffsetX = -delta * 16.0;
                                    final imageOffsetY = absDelta * 14.0;
                                    final imageOpacity =
                                        (1.0 - (absDelta * 0.45)).clamp(
                                          0.50,
                                          1.0,
                                        );
                                    final titleOffsetX = -delta * 26.0;
                                    final descriptionOffsetX = -delta * 42.0;
                                    final textOpacity =
                                        (1.0 - (absDelta * 0.65)).clamp(
                                          0.35,
                                          1.0,
                                        );
                                    return SingleChildScrollView(
                                      child: Column(
                                        children: [
                                          const SizedBox(height: 12),
                                          Transform.translate(
                                            offset: Offset(
                                              imageOffsetX,
                                              imageOffsetY,
                                            ),
                                            child: Transform.scale(
                                              scale: imageScale,
                                              child: Opacity(
                                                opacity: imageOpacity,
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
                                          ),
                                          const SizedBox(height: 24),
                                          Opacity(
                                            opacity: textOpacity,
                                            child: Column(
                                              children: [
                                                Transform.translate(
                                                  offset: Offset(
                                                    titleOffsetX,
                                                    0,
                                                  ),
                                                  child: Text(
                                                    page.titleKey.tr,
                                                    textAlign: TextAlign.center,
                                                    style: TextStyle(
                                                      fontSize: 26,
                                                      fontWeight:
                                                          FontWeight.w800,
                                                      color: AppColors.darkNavy,
                                                      // Extra line height prevents Khmer stacked vowels/subscripts from clipping.
                                                      height: isKhmer
                                                          ? 1.42
                                                          : 1.25,
                                                    ),
                                                  ),
                                                ),
                                                const SizedBox(height: 12),
                                                Transform.translate(
                                                  offset: Offset(
                                                    descriptionOffsetX,
                                                    0,
                                                  ),
                                                  child: Padding(
                                                    padding:
                                                        const EdgeInsets.symmetric(
                                                          horizontal: 8,
                                                        ),
                                                    child: Text(
                                                      page.descriptionKey.tr,
                                                      textAlign:
                                                          TextAlign.center,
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
                                                ),
                                              ],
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
                    ),
                    const SizedBox(height: 16),
                    FadeSlideEntrance(
                      delay: const Duration(milliseconds: 190),
                      duration: const Duration(milliseconds: 360),
                      offsetY: 10,
                      child: Obx(
                        () => OnboardingDotIndicator(
                          count: controller.pages.length,
                          currentIndex: controller.currentPage.value,
                          onDotTap: _animateToPage,
                        ),
                      ),
                    ),
                    const SizedBox(height: 20),
                    FadeSlideEntrance(
                      delay: const Duration(milliseconds: 240),
                      duration: const Duration(milliseconds: 380),
                      offsetY: 14,
                      child: Obx(
                        () => AnimatedSwitcher(
                          duration: disableAnimations
                              ? Duration.zero
                              : const Duration(milliseconds: 240),
                          switchInCurve: Curves.easeOutCubic,
                          switchOutCurve: Curves.easeInCubic,
                          transitionBuilder: (child, animation) =>
                              _fadeSlideActionTransition(
                                child,
                                animation,
                                disableAnimations: disableAnimations,
                                beginOffsetY: 0.12,
                              ),
                          child: controller.isFirstPage
                              ? _FirstPageBottomActions(
                                  key: const ValueKey('first_actions'),
                                  onNext: _nextPage,
                                  onSkipToHomepage: controller.skip,
                                )
                              : _PagedBottomActions(
                                  key: const ValueKey('paged_actions'),
                                  isLastPage: controller.isLastPage,
                                  onBack: _previousPage,
                                  onNext: _nextPage,
                                ),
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
              switchInCurve: Curves.easeOutCubic,
              switchOutCurve: Curves.easeInCubic,
              transitionBuilder: (child, animation) =>
                  _fadeSlideActionTransition(
                    child,
                    animation,
                    disableAnimations: disableAnimations,
                    beginOffsetY: 0.14,
                  ),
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

// Gentle fade + upward slide for bottom action changes, disabled cleanly under reduced motion.
Widget _fadeSlideActionTransition(
  Widget child,
  Animation<double> animation, {
  required bool disableAnimations,
  double beginOffsetY = 0.12,
}) {
  if (disableAnimations) {
    return child;
  }
  return FadeTransition(
    opacity: animation,
    child: SlideTransition(
      position: Tween<Offset>(
        begin: Offset(0, beginOffsetY),
        end: Offset.zero,
      ).animate(animation),
      child: child,
    ),
  );
}
