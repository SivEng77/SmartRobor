import 'package:flutter/widgets.dart';
import '../../../core/theme/app_colors.dart';

/// Animated pill + dot page indicator matching the onboarding walkthrough design.
class OnboardingDotIndicator extends StatelessWidget {
  const OnboardingDotIndicator({
    super.key,
    required this.count,
    required this.currentIndex,
    this.onDotTap,
  });

  final int count;
  final int currentIndex;
  final ValueChanged<int>? onDotTap;

  @override
  Widget build(BuildContext context) {
    final disableAnimations = MediaQuery.disableAnimationsOf(context);
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: List.generate(count, (index) {
        final isActive = index == currentIndex;
        return Semantics(
          button: onDotTap != null,
          selected: isActive,
          label: 'Page ${index + 1} of $count',
          child: GestureDetector(
            key: ValueKey('onboarding_dot_$index'),
            behavior: HitTestBehavior.opaque,
            onTap: onDotTap == null ? null : () => onDotTap!(index),
            child: Padding(
              // Keep horizontal spacing identical to the previous margin while enlarging the tap area.
              padding: const EdgeInsets.symmetric(horizontal: 4.5, vertical: 4),
              child: AnimatedContainer(
                duration: disableAnimations
                    ? Duration.zero
                    : const Duration(milliseconds: 260),
                curve: Curves.easeOutCubic,
                height: 8,
                width: isActive ? 26 : 8,
                decoration: BoxDecoration(
                  color: isActive
                      ? AppColors.primaryBlue
                      : AppColors.primaryBlue.withValues(alpha: 0.25),
                  borderRadius: BorderRadius.circular(4),
                  boxShadow: isActive
                      ? [
                          BoxShadow(
                            color: AppColors.primaryBlue.withValues(
                              alpha: 0.28,
                            ),
                            blurRadius: 8,
                            offset: const Offset(0, 2),
                          ),
                        ]
                      : const [],
                ),
              ),
            ),
          ),
        );
      }),
    );
  }
}
