import 'package:flutter/material.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/fade_slide_entrance.dart';

/// Curved blue gradient header shared by the Login and Register screens.
class LoginWaveHeader extends StatelessWidget {
  const LoginWaveHeader({
    super.key,
    required this.title,
    required this.subtitle,
    required this.isKhmer,
    required this.height,
    this.crossAxisAlignment = CrossAxisAlignment.center,
    this.textAlign = TextAlign.center,
  });

  final String title;
  final String subtitle;
  final bool isKhmer;
  final double height;
  final CrossAxisAlignment crossAxisAlignment;
  final TextAlign textAlign;

  @override
  Widget build(BuildContext context) {
    final horizontalPadding = MediaQuery.sizeOf(context).width < 360
        ? 20.0
        : 24.0;
    return ClipPath(
      clipper: _LoginWaveClipper(),
      child: Container(
        width: double.infinity,
        constraints: BoxConstraints(minHeight: height),
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              AppColors.headerNavyTop,
              AppColors.headerRoyalMid,
              AppColors.primaryBlue,
            ],
            stops: [0.0, 0.56, 1.0],
          ),
        ),
        child: SafeArea(
          bottom: false,
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Padding(
                padding: EdgeInsets.fromLTRB(
                  horizontalPadding,
                  24,
                  horizontalPadding,
                  52,
                ),
                child: SizedBox(
                  width: double.infinity,
                  // Animate only header copy so the curved blue gradient stays full-bleed during route transitions.
                  child: FadeSlideEntrance(
                    delay: const Duration(milliseconds: 70),
                    duration: const Duration(milliseconds: 380),
                    offsetY: 12,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: crossAxisAlignment,
                      children: [
                        Text(
                          title,
                          textAlign: textAlign,
                          style: TextStyle(
                            fontSize: 26,
                            fontWeight: FontWeight.w800,
                            color: AppColors.surfaceWhite,
                            height: isKhmer ? 1.42 : 1.25,
                            letterSpacing: isKhmer ? 0 : -0.3,
                          ),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          subtitle,
                          textAlign: textAlign,
                          style: TextStyle(
                            fontSize: 15.5,
                            fontWeight: FontWeight.w400,
                            color: AppColors.surfaceWhite.withValues(
                              alpha: 0.88,
                            ),
                            height: isKhmer ? 1.6 : 1.5,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _LoginWaveClipper extends CustomClipper<Path> {
  @override
  Path getClip(Size size) {
    final w = size.width;
    final h = size.height;

    return Path()
      ..lineTo(0, h * 0.86)
      ..cubicTo(w * 0.28, h * 0.72, w * 0.48, h * 0.84, w * 0.66, h * 0.89)
      ..cubicTo(w * 0.80, h * 0.93, w * 0.91, h * 0.89, w, h * 0.82)
      ..lineTo(w, 0)
      ..close();
  }

  @override
  bool shouldReclip(covariant CustomClipper<Path> oldClipper) => false;
}
