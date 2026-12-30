import 'package:flutter/widgets.dart';
import '../theme/app_colors.dart';

/// Soft light-blue-to-white vertical gradient background shared across
/// Splash and Onboarding screens.
class GradientBackground extends StatelessWidget {
  const GradientBackground({
    super.key,
    required this.child,
  });

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          stops: [0.0, 0.45, 0.85, 1.0],
          colors: [
            AppColors.skyTop,
            AppColors.skyMid,
            AppColors.surfaceWhite,
            AppColors.surfaceWhite,
          ],
        ),
      ),
      child: child,
    );
  }
}
