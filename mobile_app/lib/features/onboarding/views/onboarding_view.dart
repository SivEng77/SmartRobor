import 'dart:async';
import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../core/constants/app_assets.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';
import '../../../core/widgets/gradient_background.dart';
import '../view_models/onboarding_view_model.dart';
import '../widgets/language_option_card.dart';

/// Onboarding View owning its PageController so exit transitions never use a disposed controller.
class OnboardingView extends StatefulWidget {
  const OnboardingView({super.key});

  @override
  State<OnboardingView> createState() => _OnboardingViewState();
}

class _OnboardingViewState extends State<OnboardingView> {
  late final OnboardingViewModel controller;
  late final PageController _pageController;
  bool _precachedTourImages = false;

  @override
  void initState() {
    super.initState();
    controller = Get.find<OnboardingViewModel>();
    _pageController = PageController();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_precachedTourImages) return;
    _precachedTourImages = true;
    // Warm up walkthrough illustrations before the user enters the 4-screen tour.
    for (final asset in const [
      AppAssets.onboarding2,
      AppAssets.onboarding3,
      AppAssets.onboarding4,
      AppAssets.onboarding5,
    ]) {
      unawaited(precacheImage(AssetImage(asset), context).catchError((_) {}));
    }
  }

  void _nextStep() {
    if (controller.isLastPage) {
      controller.completeOnboarding();
      return;
    }
    if (_pageController.hasClients) {
      final disableAnimations = MediaQuery.disableAnimationsOf(context);
      final nextIndex = controller.currentPage.value + 1;
      if (disableAnimations) {
        if (nextIndex < controller.steps.length) {
          _pageController.jumpToPage(nextIndex);
        }
        return;
      }
      _pageController.nextPage(
        duration: const Duration(milliseconds: 360),
        curve: Curves.easeOutCubic,
      );
    }
  }

  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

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
                        controller: _pageController,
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
                                      delay: const Duration(milliseconds: 80),
                                      duration: const Duration(
                                        milliseconds: 400,
                                      ),
                                      offsetY: 14,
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
                                                  milliseconds: 220,
                                                ),
                                          switchInCurve: Curves.easeOutCubic,
                                          switchOutCurve: Curves.easeInCubic,
                                          transitionBuilder:
                                              (child, animation) =>
                                                  _fadeSlideSwitcherTransition(
                                                    child,
                                                    animation,
                                                    disableAnimations:
                                                        disableAnimations,
                                                    beginOffsetY: 0.08,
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
                                      delay: const Duration(milliseconds: 150),
                                      duration: const Duration(
                                        milliseconds: 460,
                                      ),
                                      offsetY: 20,
                                      beginScale: 0.94,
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
                                      Column(
                                        children: [
                                          for (
                                            var i = 0;
                                            i < controller.languages.length;
                                            i++
                                          ) ...[
                                            // Keep FadeSlideEntrance outside Obx so switching languages never replays the entrance.
                                            FadeSlideEntrance(
                                              delay: Duration(
                                                milliseconds: 230 + (i * 80),
                                              ),
                                              duration: const Duration(
                                                milliseconds: 400,
                                              ),
                                              offsetY: 16,
                                              beginScale: 0.97,
                                              child: Obx(
                                                () => LanguageOptionCard(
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
                                              ),
                                            ),
                                            if (i <
                                                controller.languages.length - 1)
                                              const SizedBox(height: 14),
                                          ],
                                        ],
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
                    FadeSlideEntrance(
                      delay: const Duration(milliseconds: 340),
                      duration: const Duration(milliseconds: 400),
                      offsetY: 14,
                      child: SizedBox(
                        width: double.infinity,
                        child: Obx(() {
                          final languageCode =
                              controller.selectedLanguageCode.value;
                          return FilledButton(
                            onPressed: _nextStep,
                            child: AnimatedSwitcher(
                              duration: disableAnimations
                                  ? Duration.zero
                                  : const Duration(milliseconds: 180),
                              switchInCurve: Curves.easeOutCubic,
                              switchOutCurve: Curves.easeInCubic,
                              transitionBuilder: (child, animation) =>
                                  _fadeSlideSwitcherTransition(
                                    child,
                                    animation,
                                    disableAnimations: disableAnimations,
                                    beginOffsetY: 0.14,
                                  ),
                              child: Text(
                                'next'.tr,
                                key: ValueKey('next_$languageCode'),
                              ),
                            ),
                          );
                        }),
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

// Combines fade and subtle vertical slide while bypassing transitions under reduced motion.
Widget _fadeSlideSwitcherTransition(
  Widget child,
  Animation<double> animation, {
  required bool disableAnimations,
  double beginOffsetY = 0.08,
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
